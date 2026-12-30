<?php

namespace App\Console\Commands;

use Illuminate\Console\Command;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Log;
use PhpMqtt\Client\MqttClient;
use PhpMqtt\Client\ConnectionSettings;
use App\Models\Turn;
use App\Models\Robot;
use App\Models\Telemetry;
use App\Models\Event;

class MqttListen extends Command
{
    protected $signature = 'mqtt:listen';
    protected $description = 'Lắng nghe các topic MQTT từ Robot Lumi và lưu vào MySQL (Tài liệu 09)';

    private function runSafe(string $context, callable $fn): void
    {
        try {
            $fn();
        } catch (\Throwable $e) {
            Log::warning("MqttListen [{$context}] lỗi tạm thời: " . $e->getMessage());
            try {
                DB::reconnect();
                $fn();
            } catch (\Throwable $retryEx) {
                $this->error("[{$context}] Không thể ghi DB sau khi reconnect: " . $retryEx->getMessage());
                Log::error("MqttListen [{$context}] thất bại: " . $retryEx->getMessage());
            }
        }
    }

    public function handle(): int
    {
        $host = (string) config('lumi.mqtt.host', '127.0.0.1');
        $port = (int) config('lumi.mqtt.port', 1883);
        $user = (string) config('lumi.mqtt.user', 'laravel');
        $pass = (string) config('lumi.mqtt.password', '');

        $this->info("Đang kết nối tới MQTT broker {$host}:{$port} với user {$user}...");

        $mqtt = new MqttClient($host, $port, 'laravel-worker-' . uniqid());
        $settings = (new ConnectionSettings)
            ->setUsername($user)
            ->setPassword($pass)
            ->setKeepAliveInterval(60);

        try {
            $mqtt->connect($settings, true);
        } catch (\Exception $e) {
            $this->error("Không thể kết nối MQTT broker: " . $e->getMessage());
            return self::FAILURE;
        }

        $this->info("Đã kết nối thành công. Đang lắng nghe lumi/# ...");

        // 1. Lắng nghe lượt hội thoại (turns)
        $mqtt->subscribe('lumi/+/turn', function (string $topic, string $message) {
            $d = json_decode($message, true);
            if (!is_array($d) || empty($d['turn_uid'])) {
                return;
            }
            $robotId = mb_substr((string) (explode('/', $topic)[1] ?? 'lumi-01'), 0, 40);
            $this->runSafe('TURN', function () use ($d, $robotId) {
                Turn::updateOrCreate(['turn_uid' => mb_substr((string) $d['turn_uid'], 0, 40)], [
                    'robot_id'   => $robotId,
                    'mode'       => mb_substr((string) ($d['mode'] ?? 'qa'), 0, 20),
                    'lang_in'    => isset($d['lang_in']) ? mb_substr((string) $d['lang_in'], 0, 16) : null,
                    'text_in'    => $d['text_in'] ?? null,
                    'lang_out'   => isset($d['lang_out']) ? mb_substr((string) $d['lang_out'], 0, 16) : null,
                    'text_out'   => $d['text_out'] ?? null,
                    'intent'     => isset($d['intent']) ? mb_substr((string) $d['intent'], 0, 64) : null,
                    'kb_ids'     => is_array($d['kb_ids'] ?? null) ? $d['kb_ids'] : [],
                    'providers'  => is_array($d['providers'] ?? null) ? $d['providers'] : null,
                    'latency_ms' => is_array($d['latency_ms'] ?? null) ? $d['latency_ms'] : null,
                ]);
                $this->info("[TURN] Đã lưu lượt {$d['turn_uid']} từ {$robotId}");
            });
        }, 1);

        // 2. Lắng nghe trạng thái robot (status) — khắc phục lỗi C3: nếu thiếu field online thì mặc định true khi robot còn gửi state
        $mqtt->subscribe('lumi/+/status', function (string $topic, string $message) {
            $d = json_decode($message, true);
            if (!is_array($d)) {
                return;
            }
            $robotId = mb_substr((string) (explode('/', $topic)[1] ?? 'lumi-01'), 0, 40);
            $isOnline = array_key_exists('online', $d) ? (bool) $d['online'] : true;
            $this->runSafe('STATUS', function () use ($d, $robotId, $isOnline) {
                Robot::updateOrCreate(['robot_id' => $robotId], [
                    'online'       => $isOnline,
                    'last_state'   => mb_substr((string) ($d['state'] ?? ($isOnline ? 'IDLE' : 'OFFLINE')), 0, 40),
                    'last_seen_at' => now(),
                ]);
            });
        }, 1);

        // 3. Lắng nghe đo lường hệ thống (telemetry)
        $mqtt->subscribe('lumi/+/telemetry', function (string $topic, string $message) {
            $d = json_decode($message, true);
            if (!is_array($d)) {
                return;
            }
            $robotId = mb_substr((string) (explode('/', $topic)[1] ?? 'lumi-01'), 0, 40);
            $this->runSafe('TELEMETRY', function () use ($d, $robotId) {
                Telemetry::create([
                    'robot_id'   => $robotId,
                    'cpu_temp_c' => is_numeric($d['cpu_temp_c'] ?? null) ? (float) $d['cpu_temp_c'] : null,
                    'cpu_pct'    => is_numeric($d['cpu_pct'] ?? null) ? (float) $d['cpu_pct'] : null,
                    'ram_pct'    => is_numeric($d['ram_pct'] ?? null) ? (float) $d['ram_pct'] : null,
                    'wifi_dbm'   => is_numeric($d['wifi_dbm'] ?? null) ? (int) $d['wifi_dbm'] : null,
                    'uptime_s'   => is_numeric($d['uptime_s'] ?? null) ? max(0, (int) $d['uptime_s']) : null,
                ]);
            });
        }, 0);

        // 4. Lắng nghe sự kiện / cảnh báo lỗi (event)
        $mqtt->subscribe('lumi/+/event', function (string $topic, string $message) {
            $d = json_decode($message, true);
            if (!is_array($d)) {
                return;
            }
            $robotId = mb_substr((string) (explode('/', $topic)[1] ?? 'lumi-01'), 0, 40);
            $this->runSafe('EVENT', function () use ($d, $robotId) {
                Event::create([
                    'robot_id' => $robotId,
                    'level'    => mb_substr((string) ($d['level'] ?? 'INFO'), 0, 10),
                    'code'     => isset($d['code']) ? mb_substr((string) $d['code'], 0, 40) : null,
                    'detail'   => is_array($d['detail'] ?? null) ? json_encode($d['detail'], JSON_UNESCAPED_UNICODE) : ($d['detail'] ?? null),
                ]);
            });
        }, 1);

        $mqtt->loop(true);
        return self::SUCCESS;
    }
}
