<?php

namespace App\Http\Controllers\Api;

use App\Http\Controllers\Controller;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Log;
use App\Models\Robot;
use App\Models\Turn;
use App\Models\Telemetry;
use App\Models\Event;
use App\Models\KnowledgeItem;
use PhpMqtt\Client\MqttClient;
use PhpMqtt\Client\ConnectionSettings;

class RobotApiController extends Controller
{
    private function robotId(): string
    {
        return (string) config('lumi.robot_id', 'lumi-01');
    }

    private function currentEstopState(string $robotId): bool
    {
        $latestEvent = Event::where('robot_id', $robotId)
            ->where('code', 'ESTOP')
            ->orderByDesc('id')
            ->first();

        return $latestEvent ? ($latestEvent->detail === 'ACTIVATED') : false;
    }

    /**
     * 1. API Trạng thái & Điều khiển Vận hành / E-Stop (Arbiter).
     */
    public function arbiter(Request $request)
    {
        $robotId = $this->robotId();

        if ($request->isMethod('get')) {
            $isEstop = $this->currentEstopState($robotId);

            return response()->json([
                'success' => true,
                'status' => [
                    'mode' => $isEstop ? 'ESTOP_LOCKED' : 'AUTONOMOUS_SECTOR_MIN',
                    'estop_triggered' => $isEstop,
                    'autonomous_enabled' => !$isEstop,
                    'safe_distance' => 0.60,
                    'stop_distance' => 0.35,
                    'linear_speed' => 0.15,
                    'angular_speed' => 0.50
                ]
            ]);
        }

        if ($request->has('estop') || $request->has('action')) {
            $action = strtolower((string) $request->input('action', ''));
            if ($action === 'release_estop') {
                $isEstop = false;
            } elseif ($action === 'estop') {
                $isEstop = true;
            } else {
                $isEstop = filter_var($request->input('estop', false), FILTER_VALIDATE_BOOLEAN);
            }

            $payload = [
                'v' => 1,
                'stop' => $isEstop,
                'ts' => microtime(true)
            ];

            $ok = $this->publishMqtt("lumi/{$robotId}/cmd/estop", json_encode($payload));

            if ($ok) {
                Event::create([
                    'robot_id' => $robotId,
                    'level' => $isEstop ? 'WARN' : 'INFO',
                    'code' => 'ESTOP',
                    'detail' => $isEstop ? 'ACTIVATED' : 'RELEASED',
                ]);
            }

            return response()->json([
                'success' => $ok,
                'estop_triggered' => $isEstop,
                'message' => $ok
                    ? ($isEstop ? 'Đã kích hoạt phanh dừng khẩn cấp E-Stop' : 'Đã mở khóa an toàn E-Stop')
                    : 'Không thể gửi lệnh E-Stop qua MQTT Broker'
            ], $ok ? 200 : 503);
        }

        $autoEnabled = filter_var($request->input('autonomous_enabled', false), FILTER_VALIDATE_BOOLEAN);
        return response()->json([
            'success' => true,
            'status' => [
                'mode' => $autoEnabled ? 'AUTONOMOUS_SECTOR_MIN' : 'MANUAL_TELEOP',
                'autonomous_enabled' => $autoEnabled,
                'estop_triggered' => $this->currentEstopState($robotId),
            ]
        ]);
    }

    /**
     * 2. API Giám sát Sức khỏe Phần cứng Thời gian thực.
     */
    public function systemStats(Request $request)
    {
        $robotId = $this->robotId();
        $tel = Telemetry::where('robot_id', $robotId)->orderByDesc('id')->first();
        $robot = Robot::where('robot_id', $robotId)->first();
        $isEstop = $this->currentEstopState($robotId);

        return response()->json([
            'online' => $robot ? (bool) $robot->online : false,
            'measured' => $tel !== null,
            'robot_id' => $robotId,
            'cpu_pct' => $tel ? (float) $tel->cpu_pct : null,
            'ram_pct' => $tel ? (float) $tel->ram_pct : null,
            'cpu_temp_c' => $tel ? (float) $tel->cpu_temp_c : null,
            'wifi_dbm' => $tel ? (int) $tel->wifi_dbm : null,
            'uptime_s' => $tel ? (int) $tel->uptime_s : 0,
            'estop_triggered' => $isEstop,
            'mode' => $robot ? $robot->last_state : 'OFFLINE',
            'timestamp' => now()->toIso8601String()
        ]);
    }

    /**
     * 3. API Dẫn đường Khuôn viên (Nav Goal).
     */
    public function navGoal(Request $request)
    {
        $validated = $request->validate([
            'robot_id' => 'nullable|string|max:40',
            'name' => 'nullable|string|max:120',
            'x' => 'required|numeric|between:-500,500',
            'y' => 'required|numeric|between:-500,500',
        ]);

        $robotId = preg_replace('/[^A-Za-z0-9_-]/', '', (string) ($validated['robot_id'] ?? $this->robotId())) ?: $this->robotId();
        $destName = trim((string) ($validated['name'] ?? 'Điểm đến'));
        $x = (float) $validated['x'];
        $y = (float) $validated['y'];

        $payload = [
            'v' => 1,
            'goal' => ['x' => $x, 'y' => $y, 'z' => 0.0],
            'dest_name' => $destName,
            'ts' => microtime(true)
        ];

        $ok = $this->publishMqtt("lumi/{$robotId}/cmd/nav_goal", json_encode($payload));

        if ($ok) {
            Event::create([
                'robot_id' => $robotId,
                'level' => 'INFO',
                'code' => 'NAV_GOAL',
                'detail' => "Bắt đầu dẫn đường đến {$destName} ({$x}, {$y})",
            ]);
        }

        return response()->json([
            'success' => $ok,
            'message' => $ok
                ? "Đã gửi lộ trình dẫn đường đến: {$destName}"
                : 'Không thể kết nối MQTT Broker để gửi lệnh dẫn đường.'
        ], $ok ? 200 : 503);
    }

    /**
     * 4. API Kích hoạt Cử chỉ Robot (Choreography).
     */
    public function choreography(Request $request)
    {
        $robotId = $this->robotId();
        $action = preg_replace('/[^A-Za-z0-9_-]/', '', (string) $request->input('action', 'VICTORY_CELEBRATION')) ?: 'VICTORY_CELEBRATION';

        $ok = $this->publishMqtt("lumi/{$robotId}/cmd/gesture", json_encode([
            'v' => 1,
            'action' => $action
        ]));

        return response()->json([
            'success' => $ok,
            'action' => $action
        ], $ok ? 200 : 503);
    }

    /**
     * 4B. API Kích hoạt Biểu cảm 3D (18 Expressions v10.0).
     */
    public function expression(Request $request)
    {
        $validated = $request->validate([
            'robot_id' => 'nullable|string|max:40',
            'expression' => 'required|string|max:32',
            'duration_s' => 'nullable|numeric|min:1|max:60',
        ]);

        $robotId = preg_replace('/[^A-Za-z0-9_-]/', '', (string) ($validated['robot_id'] ?? $this->robotId())) ?: $this->robotId();
        $expr = strtoupper(preg_replace('/[^A-Za-z0-9_]/', '', $validated['expression']) ?: 'NEUTRAL');
        $dur = (float) ($validated['duration_s'] ?? 8.0);

        $ok = $this->publishMqtt("lumi/{$robotId}/cmd/expression", json_encode([
            'v' => 1,
            'expression' => $expr,
            'duration_s' => $dur,
            'ts' => microtime(true),
        ]));

        if ($ok) {
            Event::create([
                'robot_id' => $robotId,
                'level' => 'INFO',
                'code' => 'CMD_EXPRESSION',
                'detail' => "Biểu cảm API: {$expr}",
            ]);
        }

        return response()->json([
            'success' => $ok,
            'robot_id' => $robotId,
            'expression' => $expr,
        ], $ok ? 200 : 503);
    }

    /**
     * 4C. API Kích hoạt 8 Chế độ Tự chủ Thông minh (v10.0).
     */
    public function smartMode(Request $request)
    {
        $validated = $request->validate([
            'robot_id' => 'nullable|string|max:40',
            'mode' => 'required|string|max:40',
        ]);

        $robotId = preg_replace('/[^A-Za-z0-9_-]/', '', (string) ($validated['robot_id'] ?? $this->robotId())) ?: $this->robotId();
        $mode = strtoupper(preg_replace('/[^A-Za-z0-9_]/', '', $validated['mode']) ?: 'CONCIERGE_GREET');

        $ok = $this->publishMqtt("lumi/{$robotId}/cmd/smart_mode", json_encode([
            'v' => 1,
            'mode' => $mode,
            'ts' => microtime(true),
        ]));

        if ($ok) {
            Event::create([
                'robot_id' => $robotId,
                'level' => 'INFO',
                'code' => 'CMD_SMART_MODE',
                'detail' => "Chế độ tự chủ API: {$mode}",
            ]);
        }

        return response()->json([
            'success' => $ok,
            'robot_id' => $robotId,
            'mode' => $mode,
        ], $ok ? 200 : 503);
    }

    /**
     * 4D. API Danh sách đội Robot & Telemetry mới nhất (v10.0).
     */
    public function fleet()
    {
        $robots = Robot::orderBy('robot_id')->get();
        $items = $robots->map(function ($r) {
            $tel = Telemetry::where('robot_id', $r->robot_id)->orderByDesc('id')->first();
            return [
                'robot_id' => $r->robot_id,
                'name' => $r->name ?: $r->robot_id,
                'location' => $r->location ?: 'Sảnh chính HPC',
                'online' => (bool) $r->online,
                'last_state' => $r->last_state ?: ($r->online ? 'IDLE' : 'OFFLINE'),
                'last_seen_at' => $r->last_seen_at ? $r->last_seen_at->toIso8601String() : null,
                'estop_triggered' => $this->currentEstopState($r->robot_id),
                'telemetry' => $tel ? [
                    'cpu_pct' => $tel->cpu_pct !== null ? (float) $tel->cpu_pct : null,
                    'ram_pct' => $tel->ram_pct !== null ? (float) $tel->ram_pct : null,
                    'cpu_temp_c' => $tel->cpu_temp_c !== null ? (float) $tel->cpu_temp_c : null,
                    'wifi_dbm' => $tel->wifi_dbm,
                    'uptime_s' => $tel->uptime_s,
                ] : null,
            ];
        })->values();

        return response()->json([
            'success' => true,
            'count' => $items->count(),
            'online_count' => $robots->where('online', true)->count(),
            'robots' => $items,
        ]);
    }

    /**
     * 4E. API Snapshot Tổng quan Dashboard (v10.0).
     */
    public function dashboardSnapshot(Request $request)
    {
        return app(\App\Http\Controllers\DashboardController::class)->snapshot($request);
    }

    /**
     * 5. API Đối thoại & Tra cứu Tri thức Kiosk.
     */
    public function chat(Request $request)
    {
        $robotId = $this->robotId();
        $text = trim((string) $request->input('text', ''));
        $lang = preg_replace('/[^a-zA-Z_-]/', '', (string) $request->input('lang', 'vi')) ?: 'vi';
        $turnId = trim((string) $request->input('turn_id', 'turn-' . round(microtime(true) * 1000)));
        $t0 = microtime(true);

        if (empty($text)) {
            return response()->json(['reply' => 'Tôi chưa nghe rõ câu hỏi của bạn.']);
        }

        $tokens = array_values(array_filter(
            preg_split('/[\s,?.!;:\/()]+/u', mb_strtolower($text)),
            fn ($w) => mb_strlen($w) >= 2
        ));
        $escapedFull = addcslashes($text, '%_\\');

        $kbQuery = KnowledgeItem::where('is_active', true)
            ->where(function ($q) use ($lang) {
                $q->where('lang', $lang)->orWhere('lang', 'vi');
            });

        $kbMatch = (clone $kbQuery)
            ->where(function ($q) use ($escapedFull, $tokens) {
                $q->where('title', 'LIKE', "%{$escapedFull}%")
                  ->orWhere('keywords', 'LIKE', "%{$escapedFull}%")
                  ->orWhere('content', 'LIKE', "%{$escapedFull}%");
                foreach (array_slice($tokens, 0, 5) as $tok) {
                    $esc = addcslashes($tok, '%_\\');
                    $q->orWhere('title', 'LIKE', "%{$esc}%")
                      ->orWhere('keywords', 'LIKE', "%{$esc}%");
                }
            })
            ->orderByRaw('CASE WHEN lang = ? THEN 0 ELSE 1 END', [$lang])
            ->first();

        if ($kbMatch) {
            $reply = $kbMatch->content;
            $intent = 'campus_info';
        } else {
            $reply = "Chào bạn! Tôi là Robot Lumi của trường Cao đẳng Công nghệ Bách khoa Hà Nội (HPC). Tôi có thể hỗ trợ bạn tìm phòng, xem lịch học và dẫn đường khuôn viên.";
            $intent = 'smalltalk';
        }

        $elapsedMs = (int) round((microtime(true) - $t0) * 1000);

        try {
            Turn::create([
                'turn_uid' => mb_substr($turnId, 0, 40),
                'robot_id' => $robotId,
                'mode' => 'qa',
                'lang_in' => mb_substr($lang, 0, 8),
                'text_in' => $text,
                'lang_out' => mb_substr($lang, 0, 8),
                'text_out' => $reply,
                'intent' => $intent,
                'kb_ids' => $kbMatch ? [$kbMatch->id] : [],
                'latency_ms' => ['total' => $elapsedMs]
            ]);
        } catch (\Exception $e) {
            Log::warning("Lỗi lưu turn vào MySQL: " . $e->getMessage());
        }

        return response()->json([
            'reply' => $reply,
            'text' => $reply,
            'emotion' => 'speak',
            'intent' => $intent,
            'turn_id' => $turnId,
            'latency_ms' => $elapsedMs,
        ]);
    }

    /**
     * 6. API Tổng hợp âm thanh TTS.
     */
    public function tts(Request $request)
    {
        $robotId = $this->robotId();
        $text = trim((string) $request->input('text', ''));
        $ok = true;

        if (!empty($text)) {
            $ok = $this->publishMqtt("lumi/{$robotId}/cmd/say", json_encode([
                'v' => 1,
                'text' => $text,
                'lang' => (string) $request->input('lang', 'vi')
            ]));
        }

        return response()->json([
            'status' => $ok ? 'queued' : 'broker_unavailable',
            'message' => $ok
                ? 'Lệnh phát âm đã được chuyển giao cho Robot.'
                : 'Không thể kết nối MQTT Broker; vui lòng dùng Web Speech trên trình duyệt.'
        ], $ok ? 200 : 503);
    }

    /**
     * Helper gửi bản tin MQTT tới Mosquitto Broker (đọc từ config/lumi.php).
     */
    private function publishMqtt(string $topic, string $payload): bool
    {
        try {
            $host = (string) config('lumi.mqtt.host', 'mosquitto');
            $port = (int) config('lumi.mqtt.port', 1883);
            $user = (string) config('lumi.mqtt.user', 'laravel');
            $pass = (string) config('lumi.mqtt.password', '');

            $mqtt = new MqttClient($host, $port, 'laravel-api-' . uniqid());
            $settings = (new ConnectionSettings)->setUsername($user)->setPassword($pass);
            $mqtt->connect($settings, true);
            $mqtt->publish($topic, $payload, 1);
            $mqtt->disconnect();
            return true;
        } catch (\Exception $e) {
            Log::error("Lỗi gửi MQTT trên topic [{$topic}]: " . $e->getMessage());
            return false;
        }
    }
}
