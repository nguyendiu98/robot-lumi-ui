<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;
use App\Models\Robot;
use App\Models\Turn;
use App\Models\KnowledgeItem;
use App\Models\Telemetry;
use App\Models\Event;
use PhpMqtt\Client\MqttClient;
use PhpMqtt\Client\ConnectionSettings;

class DashboardController extends Controller
{
    private const EXPRESSIONS = [
        'NEUTRAL', 'HAPPY', 'EXCITED', 'GREETING', 'LISTENING', 'THINKING',
        'SPEAKING', 'SURPRISED', 'CURIOUS', 'WINK', 'LOVE', 'SHY',
        'SAD', 'ANGRY', 'SLEEPY', 'ALERT', 'PROUD', 'DANCING',
    ];

    private const SMART_MODES = [
        'CONCIERGE_GREET', 'SMART_EXPLORE', 'GUIDED_TOUR', 'FOLLOW_PERSON',
        'SECURITY_PATROL', 'OBSTACLE_SHIELD', 'ECO_STANDBY', 'SHOWCASE_DEMO',
    ];

    private function checkMqttBroker(string $host, int $port): bool
    {
        $sock = @fsockopen($host, $port, $errno, $errstr, 0.4);
        if ($sock) {
            fclose($sock);
            return true;
        }
        return false;
    }

    private function computeLatencyPercentiles($turns): array
    {
        $latencies = $turns
            ->map(fn ($t) => is_array($t->latency_ms) && isset($t->latency_ms['total']) ? (float) $t->latency_ms['total'] : null)
            ->filter(fn ($v) => $v !== null && $v > 0)
            ->sort()
            ->values();

        if ($latencies->isEmpty()) {
            return ['median' => null, 'p95' => null];
        }

        $cnt = $latencies->count();
        $mid = intdiv($cnt, 2);
        $median = ($cnt % 2 === 1)
            ? (int) round($latencies[$mid])
            : (int) round(($latencies[$mid - 1] + $latencies[$mid]) / 2);

        $p95Idx = min($cnt - 1, (int) floor(($cnt - 1) * 0.95));
        $p95 = (int) round($latencies[$p95Idx]);

        return ['median' => $median, 'p95' => $p95];
    }

    public function index()
    {
        $robots = Robot::orderBy('robot_id')->get();
        $recentTurns = Turn::orderByDesc('id')->limit(30)->get();
        $knowledgeItems = KnowledgeItem::orderByDesc('id')->limit(150)->get();
        $latestTelemetry = Telemetry::orderByDesc('id')->limit(24)->get();
        $latestEvents = Event::orderByDesc('id')->limit(20)->get();

        $totalTurns = Turn::count();
        $totalKb = KnowledgeItem::where('is_active', true)->count();
        $totalKbAll = KnowledgeItem::count();
        $outboxSyncCount = Event::where('code', 'OUTBOX_SYNC')->count();

        $latStats = $this->computeLatencyPercentiles($recentTurns);
        $medianLatencyMs = $latStats['median'];
        $p95LatencyMs = $latStats['p95'];

        $mqttHost = (string) config('lumi.mqtt.host', '127.0.0.1');
        $mqttPort = (int) config('lumi.mqtt.port', 1883);
        $brokerOnline = $this->checkMqttBroker($mqttHost, $mqttPort);
        $edgeUrl = (string) config('lumi.edge_url', 'http://127.0.0.1:8085');
        $appVersion = (string) config('lumi.version', '10.0.0');

        return view('dashboard', compact(
            'robots',
            'recentTurns',
            'knowledgeItems',
            'latestTelemetry',
            'latestEvents',
            'totalTurns',
            'totalKb',
            'totalKbAll',
            'outboxSyncCount',
            'medianLatencyMs',
            'p95LatencyMs',
            'brokerOnline',
            'mqttHost',
            'mqttPort',
            'edgeUrl',
            'appVersion'
        ));
    }

    /**
     * API JSON thời gian thực cho bảng điều khiển (AJAX live refresh không reload trang).
     */
    public function snapshot(Request $request)
    {
        $q = trim((string) $request->query('q', ''));
        $mode = trim((string) $request->query('mode', ''));

        $robots = Robot::orderBy('robot_id')->get();
        $turnQuery = Turn::orderByDesc('id');
        if ($mode !== '' && in_array($mode, ['qa', 'translate', 'practice', 'pronounce', 'roleplay'], true)) {
            $turnQuery->where('mode', $mode);
        }
        if ($q !== '') {
            $esc = addcslashes($q, '%_\\');
            $turnQuery->where(function ($sub) use ($esc) {
                $sub->where('text_in', 'like', "%{$esc}%")
                    ->orWhere('text_out', 'like', "%{$esc}%")
                    ->orWhere('turn_uid', 'like', "%{$esc}%")
                    ->orWhere('intent', 'like', "%{$esc}%");
            });
        }

        $recentTurns = $turnQuery->limit(25)->get();
        $latestTelemetry = Telemetry::orderByDesc('id')->limit(24)->get();
        $latestEvents = Event::orderByDesc('id')->limit(20)->get();

        $latStats = $this->computeLatencyPercentiles($recentTurns);
        $mqttHost = (string) config('lumi.mqtt.host', '127.0.0.1');
        $mqttPort = (int) config('lumi.mqtt.port', 1883);
        $brokerOnline = $this->checkMqttBroker($mqttHost, $mqttPort);

        $chronoTel = $latestTelemetry->reverse()->values();
        $chronoTurns = $recentTurns->reverse()->values();

        return response()->json([
            'ok' => true,
            'timestamp' => now()->toIso8601String(),
            'broker_online' => $brokerOnline,
            'mqtt_host' => $mqttHost,
            'mqtt_port' => $mqttPort,
            'kpis' => [
                'online_robots' => $robots->where('online', true)->count(),
                'total_robots' => max($robots->count(), 1),
                'total_turns' => Turn::count(),
                'active_kb' => KnowledgeItem::where('is_active', true)->count(),
                'total_kb' => KnowledgeItem::count(),
                'outbox_sync_count' => Event::where('code', 'OUTBOX_SYNC')->count(),
                'median_latency_ms' => $latStats['median'],
                'p95_latency_ms' => $latStats['p95'],
            ],
            'sparklines' => [
                'cpu' => $chronoTel->pluck('cpu_pct')->filter(fn ($v) => $v !== null)->map(fn ($v) => round((float) $v, 1))->values(),
                'ram' => $chronoTel->pluck('ram_pct')->filter(fn ($v) => $v !== null)->map(fn ($v) => round((float) $v, 1))->values(),
                'temp' => $chronoTel->pluck('cpu_temp_c')->filter(fn ($v) => $v !== null)->map(fn ($v) => round((float) $v, 1))->values(),
                'latency' => $chronoTurns->map(fn ($t) => is_array($t->latency_ms) && isset($t->latency_ms['total']) ? round((float) $t->latency_ms['total']) : null)->filter(fn ($v) => $v !== null)->values(),
            ],
            'robots' => $robots->map(fn ($r) => [
                'robot_id' => $r->robot_id,
                'name' => $r->name ?: $r->robot_id,
                'location' => $r->location ?: 'Sảnh chính HPC',
                'online' => (bool) $r->online,
                'last_state' => $r->last_state ?: ($r->online ? 'IDLE' : 'OFFLINE'),
                'last_seen_at' => $r->last_seen_at ? $r->last_seen_at->format('H:i:s d/m/Y') : '--',
            ])->values(),
            'turns' => $recentTurns->take(20)->map(fn ($t) => [
                'turn_uid' => $t->turn_uid,
                'robot_id' => $t->robot_id,
                'mode' => $t->mode,
                'lang_in' => $t->lang_in,
                'text_in' => $t->text_in,
                'lang_out' => $t->lang_out,
                'text_out' => $t->text_out,
                'intent' => $t->intent,
                'latency_total' => is_array($t->latency_ms) && isset($t->latency_ms['total']) ? $t->latency_ms['total'] : null,
                'created_at' => $t->created_at ? $t->created_at->format('H:i:s') : '--',
            ])->values(),
            'telemetry' => $latestTelemetry->take(10)->map(fn ($tel) => [
                'robot_id' => $tel->robot_id,
                'cpu_temp_c' => $tel->cpu_temp_c !== null ? (float) $tel->cpu_temp_c : null,
                'cpu_pct' => $tel->cpu_pct !== null ? (float) $tel->cpu_pct : null,
                'ram_pct' => $tel->ram_pct !== null ? (float) $tel->ram_pct : null,
                'wifi_dbm' => $tel->wifi_dbm,
                'uptime_s' => $tel->uptime_s,
            ])->values(),
            'events' => $latestEvents->take(12)->map(fn ($ev) => [
                'robot_id' => $ev->robot_id,
                'level' => strtoupper((string) $ev->level),
                'code' => $ev->code ?? '--',
                'detail' => $ev->detail ?? '',
                'created_at' => $ev->created_at ? $ev->created_at->format('H:i:s d/m') : '--',
            ])->values(),
        ]);
    }

    /**
     * Thăm dò không tiết lộ khóa bí mật tới Trạm Biên Robot LUMI (:8085) cho mục Huấn luyện & Nhà cung cấp AI.
     */
    public function edgeStatus()
    {
        $edgeUrl = (string) config('lumi.edge_url', 'http://127.0.0.1:8085');
        $result = [
            'online' => false,
            'edge_url' => $edgeUrl,
            'uptime_s' => null,
            'capabilities' => [],
            'capabilities_active' => 0,
            'capabilities_total' => 0,
            'active_model' => null,
            'cpu_pct' => null,
            'ram_pct' => null,
            'outbox_events' => Event::where('code', 'OUTBOX_SYNC')->orderByDesc('id')->limit(10)->get()->map(fn ($ev) => [
                'robot_id' => $ev->robot_id,
                'level' => strtoupper((string) $ev->level),
                'detail' => $ev->detail,
                'created_at' => $ev->created_at ? $ev->created_at->format('H:i:s d/m') : '--',
            ])->values(),
        ];

        try {
            $healthResp = Http::connectTimeout(1)->timeout(1.5)->get("{$edgeUrl}/api/healthz");
            if ($healthResp->successful()) {
                $hData = $healthResp->json() ?? [];
                $result['online'] = (bool) ($hData['ok'] ?? true);
                $result['uptime_s'] = $hData['uptime_s'] ?? null;

                $capResp = Http::connectTimeout(1)->timeout(1.5)->get("{$edgeUrl}/api/system/capabilities");
                if ($capResp->successful()) {
                    $caps = $capResp->json('capabilities') ?? [];
                    if (is_array($caps)) {
                        $activeCnt = 0;
                        foreach ($caps as $key => $info) {
                            $st = strtoupper((string) ($info['status'] ?? 'UNKNOWN'));
                            if ($st === 'ACTIVE') {
                                $activeCnt++;
                            }
                            $result['capabilities'][] = [
                                'key' => (string) $key,
                                'status' => $st,
                                'detail' => (string) ($info['detail'] ?? ''),
                            ];
                        }
                        $result['capabilities_active'] = $activeCnt;
                        $result['capabilities_total'] = count($caps);
                        if (isset($caps['cloud_llm']['detail'])) {
                            $result['active_model'] = (string) $caps['cloud_llm']['detail'];
                        }
                    }
                }

                $statsResp = Http::connectTimeout(1)->timeout(1.5)->get("{$edgeUrl}/api/system_stats");
                if ($statsResp->successful()) {
                    $stData = $statsResp->json() ?? [];
                    $result['cpu_pct'] = $stData['cpu'] ?? ($stData['cpu_pct'] ?? null);
                    $result['ram_pct'] = $stData['ram_pct'] ?? null;
                }
            }
        } catch (\Throwable $e) {
            Log::debug("Edge status probe offline ({$edgeUrl}): " . $e->getMessage());
        }

        return response()->json($result);
    }

    public function changeMode(Request $request, string $robotId)
    {
        $validated = $request->validate([
            'mode' => 'required|in:qa,translate,practice,pronounce,roleplay',
            'src' => 'nullable|in:vi,en,zh,ko,ja',
            'dst' => 'nullable|in:vi,en,zh,ko,ja',
        ]);

        $mode = $validated['mode'];
        $src = $validated['src'] ?? 'vi';
        $dst = $validated['dst'] ?? 'en';

        $ok = $this->publishMqtt("lumi/{$robotId}/cmd/mode", json_encode([
            'v' => 1,
            'mode' => $mode,
            'src' => $src,
            'dst' => $dst,
        ]));

        if (!$ok) {
            return back()->with('error', "LỖI MQTT: Không thể kết nối tới Broker để gửi lệnh đổi chế độ sang {$robotId}.");
        }

        Event::create([
            'robot_id' => $robotId,
            'level' => 'INFO',
            'code' => 'CMD_MODE',
            'detail' => "Chuyển chế độ sang {$mode} ({$src} -> {$dst})",
        ]);

        return back()->with('success', "Đã gửi lệnh đổi chế độ {$mode} sang {$robotId}.");
    }

    public function sayPhrase(Request $request, string $robotId)
    {
        $validated = $request->validate([
            'text' => 'required|string|max:500',
            'lang' => 'nullable|in:vi,en,zh,ko,ja',
        ]);

        $text = trim($validated['text']);
        $lang = $validated['lang'] ?? 'vi';

        $ok = $this->publishMqtt("lumi/{$robotId}/cmd/say", json_encode([
            'v' => 1,
            'text' => $text,
            'lang' => $lang,
        ]));

        if (!$ok) {
            return back()->with('error', "LỖI MQTT: Không thể kết nối tới Broker để gửi câu nói tới {$robotId}.");
        }

        Event::create([
            'robot_id' => $robotId,
            'level' => 'INFO',
            'code' => 'CMD_SAY',
            'detail' => "[{$lang}] " . mb_substr($text, 0, 140),
        ]);

        return back()->with('success', "Đã gửi câu thoại [{$lang}] tới {$robotId}.");
    }

    public function setExpression(Request $request, string $robotId)
    {
        $validated = $request->validate([
            'expression' => 'required|in:' . implode(',', self::EXPRESSIONS),
            'duration_s' => 'nullable|numeric|min:1|max:60',
        ]);

        $expr = $validated['expression'];
        $dur = (float) ($validated['duration_s'] ?? 8.0);

        $ok = $this->publishMqtt("lumi/{$robotId}/cmd/expression", json_encode([
            'v' => 1,
            'expression' => $expr,
            'duration_s' => $dur,
            'ts' => microtime(true),
        ]));

        if (!$ok) {
            return back()->with('error', "LỖI MQTT: Không thể gửi biểu cảm {$expr} tới {$robotId}.");
        }

        Event::create([
            'robot_id' => $robotId,
            'level' => 'INFO',
            'code' => 'CMD_EXPRESSION',
            'detail' => "Biểu cảm 3D: {$expr} ({$dur}s)",
        ]);

        return back()->with('success', "Đã kích hoạt biểu cảm {$expr} trên {$robotId}.");
    }

    public function setSmartMode(Request $request, string $robotId)
    {
        $validated = $request->validate([
            'smart_mode' => 'required|in:' . implode(',', self::SMART_MODES),
        ]);

        $smartMode = $validated['smart_mode'];

        $ok = $this->publishMqtt("lumi/{$robotId}/cmd/smart_mode", json_encode([
            'v' => 1,
            'mode' => $smartMode,
            'ts' => microtime(true),
        ]));

        if (!$ok) {
            return back()->with('error', "LỖI MQTT: Không thể kích hoạt chế độ tự chủ {$smartMode} cho {$robotId}.");
        }

        Event::create([
            'robot_id' => $robotId,
            'level' => 'INFO',
            'code' => 'CMD_SMART_MODE',
            'detail' => "Chế độ tự chủ 3D: {$smartMode}",
        ]);

        return back()->with('success', "Đã bật chế độ tự chủ {$smartMode} trên {$robotId}.");
    }

    public function sendNavGoal(Request $request, string $robotId)
    {
        $validated = $request->validate([
            'name' => 'required|string|max:120',
            'x' => 'required|numeric|between:-500,500',
            'y' => 'required|numeric|between:-500,500',
        ]);

        $destName = trim($validated['name']);
        $x = (float) $validated['x'];
        $y = (float) $validated['y'];

        $ok = $this->publishMqtt("lumi/{$robotId}/cmd/nav_goal", json_encode([
            'v' => 1,
            'goal' => ['x' => $x, 'y' => $y, 'z' => 0.0],
            'dest_name' => $destName,
            'ts' => microtime(true),
        ]));

        if (!$ok) {
            return back()->with('error', "LỖI MQTT: Không thể gửi lộ trình tới {$destName} cho {$robotId}.");
        }

        Event::create([
            'robot_id' => $robotId,
            'level' => 'INFO',
            'code' => 'NAV_GOAL',
            'detail' => "Dẫn đường tới {$destName} ({$x}, {$y})",
        ]);

        return back()->with('success', "Đã gửi mục tiêu dẫn đường tới {$destName} ({$x}, {$y}) cho {$robotId}.");
    }

    public function emergencyStop(Request $request, string $robotId)
    {
        $ok = $this->publishMqtt("lumi/{$robotId}/cmd/estop", json_encode([
            'v' => 1,
            'stop' => true,
            'ts' => microtime(true),
        ]));

        if (!$ok) {
            return back()->with('error', "CẢNH BÁO NGUY HIỂM: Không thể kết nối MQTT! Lệnh DỪNG KHẨN CHƯA ĐƯỢC GỬI tới {$robotId}. Hãy dùng nút dừng phần cứng!");
        }

        Event::create([
            'robot_id' => $robotId,
            'level' => 'WARN',
            'code' => 'ESTOP',
            'detail' => 'ACTIVATED',
        ]);

        return back()->with('warn', "ĐÃ GỬI THÀNH CÔNG: Tín hiệu DỪNG KHẨN (E-STOP) tới {$robotId} qua MQTT.");
    }

    public function releaseEstop(Request $request, string $robotId)
    {
        $ok = $this->publishMqtt("lumi/{$robotId}/cmd/estop", json_encode([
            'v' => 1,
            'stop' => false,
            'ts' => microtime(true),
        ]));

        if (!$ok) {
            return back()->with('error', "LỖI MQTT: Không thể gửi lệnh mở khóa E-Stop tới {$robotId}.");
        }

        Event::create([
            'robot_id' => $robotId,
            'level' => 'INFO',
            'code' => 'ESTOP',
            'detail' => 'RELEASED',
        ]);

        return back()->with('success', "Đã mở khóa an toàn E-Stop cho {$robotId}.");
    }

    public function storeKnowledge(Request $request)
    {
        $validated = $request->validate([
            'category' => 'required|string|max:50',
            'lang' => 'required|in:vi,en,zh,ko,ja',
            'title' => 'required|string|max:200',
            'content' => 'required|string|max:4000',
            'keywords' => 'nullable|string|max:500',
        ]);

        KnowledgeItem::create(array_merge($validated, ['is_active' => true]));
        return back()->with('success', 'Đã thêm mục tri thức mới vào hệ thống.');
    }

    public function updateKnowledge(Request $request, int $id)
    {
        $item = KnowledgeItem::findOrFail($id);
        $validated = $request->validate([
            'category' => 'required|string|max:50',
            'lang' => 'required|in:vi,en,zh,ko,ja',
            'title' => 'required|string|max:200',
            'content' => 'required|string|max:4000',
            'keywords' => 'nullable|string|max:500',
            'is_active' => 'nullable|boolean',
        ]);

        $item->update([
            'category' => trim($validated['category']),
            'lang' => $validated['lang'],
            'title' => trim($validated['title']),
            'content' => trim($validated['content']),
            'keywords' => isset($validated['keywords']) ? trim((string) $validated['keywords']) : null,
            'is_active' => $request->has('is_active') ? (bool) $request->boolean('is_active') : $item->is_active,
        ]);

        return back()->with('success', "Đã cập nhật mục tri thức #{$item->id} ({$item->title}).");
    }

    public function toggleKnowledge(int $id)
    {
        $item = KnowledgeItem::findOrFail($id);
        $item->is_active = !$item->is_active;
        $item->save();

        $stateTxt = $item->is_active ? 'KÍCH HOẠT' : 'TẠM ẨN';
        return back()->with('success', "Đã chuyển mục tri thức #{$item->id} sang trạng thái {$stateTxt}.");
    }

    public function destroyKnowledge(int $id)
    {
        $item = KnowledgeItem::findOrFail($id);
        $title = $item->title;
        $item->delete();

        return back()->with('warn', "Đã xóa mục tri thức #{$id}: {$title}.");
    }

    /**
     * Xuất toàn bộ kho tri thức ra tệp CSV chuẩn UTF-8 BOM tương thích data/kb_seed.csv.
     */
    public function exportKnowledgeCsv()
    {
        $items = KnowledgeItem::orderBy('id')->get();
        $filename = 'lumi_hpc_kb_' . now()->format('Ymd_His') . '.csv';

        return response()->streamDownload(function () use ($items) {
            $out = fopen('php://output', 'w');
            // UTF-8 BOM giúp Excel hiển thị đúng tiếng Việt
            fwrite($out, "\xEF\xBB\xBF");
            fputcsv($out, ['category', 'lang', 'title', 'content', 'keywords', 'is_active']);
            foreach ($items as $it) {
                fputcsv($out, [
                    $it->category,
                    $it->lang,
                    $it->title,
                    $it->content,
                    $it->keywords ?? '',
                    $it->is_active ? '1' : '0',
                ]);
            }
            fclose($out);
        }, $filename, [
            'Content-Type' => 'text/csv; charset=UTF-8',
        ]);
    }

    private function publishMqtt(string $topic, string $payload): bool
    {
        try {
            $host = (string) config('lumi.mqtt.host', '127.0.0.1');
            $port = (int) config('lumi.mqtt.port', 1883);
            $user = (string) config('lumi.mqtt.user', 'laravel');
            $pass = (string) config('lumi.mqtt.password', '');

            $mqtt = new MqttClient($host, $port, 'laravel-web-' . uniqid());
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
