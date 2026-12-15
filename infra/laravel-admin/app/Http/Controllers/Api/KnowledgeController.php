<?php

namespace App\Http\Controllers\Api;

use App\Http\Controllers\Controller;
use Illuminate\Http\Request;
use App\Models\KnowledgeItem;
use App\Models\Turn;
use App\Models\Event;

class KnowledgeController extends Controller
{
    /**
     * Tra cứu kiến thức cho robot (tài liệu 09, mục 5.3).
     */
    public function search(Request $request)
    {
        $q = trim((string) $request->query('q', ''));
        $lang = trim((string) $request->query('lang', 'vi'));
        $limit = max(1, min((int) $request->query('limit', 3), 50));

        if ($q === '') {
            return response()->json([]);
        }

        $query = KnowledgeItem::where('is_active', true);
        if ($lang !== '') {
            $query->where('lang', $lang);
        }

        $escapedLike = addcslashes($q, '%_\\');

        if (config('database.default') === 'mysql') {
            $sanitizedFt = trim(preg_replace('/[+\-><()~*"@]+/', ' ', $q) ?? '');
            $items = collect();
            if ($sanitizedFt !== '') {
                try {
                    $items = (clone $query)->whereRaw(
                        "MATCH(title, content, keywords) AGAINST(? IN BOOLEAN MODE)",
                        [$sanitizedFt]
                    )->limit($limit)->get();
                } catch (\Throwable $e) {
                    $items = collect();
                }
            }

            if ($items->isEmpty()) {
                $items = $query->where(function ($sub) use ($escapedLike) {
                    $sub->where('title', 'like', "%{$escapedLike}%")
                        ->orWhere('keywords', 'like', "%{$escapedLike}%")
                        ->orWhere('content', 'like', "%{$escapedLike}%");
                })->limit($limit)->get();
            }
        } else {
            $items = $query->where(function ($sub) use ($escapedLike) {
                $sub->where('title', 'like', "%{$escapedLike}%")
                    ->orWhere('keywords', 'like', "%{$escapedLike}%")
                    ->orWhere('content', 'like', "%{$escapedLike}%");
            })->limit($limit)->get();
        }

        return response()->json($items);
    }

    /**
     * Xuất kiến thức cho robot đệm cục bộ (tài liệu 03, bảng 12).
     */
    public function export(Request $request)
    {
        $since = $request->query('since');
        $query = KnowledgeItem::where('is_active', true);
        if ($since) {
            try {
                $dt = \Carbon\Carbon::parse($since);
                $query->where('updated_at', '>=', $dt);
            } catch (\Throwable $e) {
                return response()->json(['error' => 'Tham số since không phải ngày giờ hợp lệ'], 422);
            }
        }
        return response()->json($query->get());
    }

    /**
     * Tiếp nhận bản tin turn qua HTTP khi cổng MQTT bị chặn (đường lui).
     */
    public function storeTurn(Request $request)
    {
        $validated = $request->validate([
            'turn_uid' => 'required|string|max:40',
            'robot_id' => 'nullable|string|max:40',
            'mode' => 'nullable|string|max:20',
            'lang_in' => 'nullable|string|max:16',
            'text_in' => 'nullable|string|max:4000',
            'lang_out' => 'nullable|string|max:16',
            'text_out' => 'nullable|string|max:4000',
            'intent' => 'nullable|string|max:64',
            'kb_ids' => 'nullable|array',
            'providers' => 'nullable|array',
            'latency_ms' => 'nullable|array',
        ]);

        $turn = Turn::updateOrCreate(['turn_uid' => $validated['turn_uid']], [
            'robot_id'   => $validated['robot_id'] ?? config('lumi.robot_id', 'lumi-01'),
            'mode'       => $validated['mode'] ?? 'qa',
            'lang_in'    => $validated['lang_in'] ?? null,
            'text_in'    => $validated['text_in'] ?? null,
            'lang_out'   => $validated['lang_out'] ?? null,
            'text_out'   => $validated['text_out'] ?? null,
            'intent'     => $validated['intent'] ?? null,
            'kb_ids'     => $validated['kb_ids'] ?? [],
            'providers'  => $validated['providers'] ?? null,
            'latency_ms' => $validated['latency_ms'] ?? null,
        ]);

        return response()->json(['status' => 'success', 'id' => $turn->id]);
    }

    /**
     * Cổng tiếp nhận đồng bộ lũy đẳng từ SQLite Outbox Worker trạm biên (v10.0).
     * Tương thích trực tiếp lumi_os/runtime/outbox.py: {idempotency_key, event_type, payload}.
     */
    public function receiveOutboxSync(Request $request)
    {
        $key = trim((string) (
            $request->input('idempotency_key')
            ?? $request->header('X-Idempotency-Key')
            ?? $request->input('event_id')
            ?? ''
        ));
        if ($key === '') {
            return response()->json(['error' => 'Thiếu idempotency_key để đảm bảo đồng bộ lũy đẳng.'], 422);
        }

        $eventType = mb_substr(trim((string) $request->input('event_type', 'generic')), 0, 48);
        $payload = $request->input('payload', []);
        if (!is_array($payload)) {
            $payload = ['raw' => (string) $payload];
        }

        $robotId = mb_substr((string) ($payload['robot_id'] ?? config('lumi.robot_id', 'lumi-01')), 0, 40);
        $keyTag = '[key:' . mb_substr($key, 0, 64) . ']';

        // Kiểm tra trùng lặp lũy đẳng (idempotent deduplication)
        $existing = Event::where('code', 'OUTBOX_SYNC')
            ->where('detail', 'like', $keyTag . '%')
            ->first();
        if ($existing) {
            return response()->json([
                'success' => true,
                'idempotency_key' => $key,
                'deduplicated' => true,
                'event_id' => $existing->id,
            ]);
        }

        // Xử lý dữ liệu nghiệp vụ theo loại sự kiện
        if ($eventType === 'turn' && !empty($payload['turn_uid'])) {
            Turn::updateOrCreate(['turn_uid' => mb_substr((string) $payload['turn_uid'], 0, 40)], [
                'robot_id'   => $robotId,
                'mode'       => mb_substr((string) ($payload['mode'] ?? 'qa'), 0, 20),
                'lang_in'    => isset($payload['lang_in']) ? mb_substr((string) $payload['lang_in'], 0, 16) : null,
                'text_in'    => isset($payload['text_in']) ? (string) $payload['text_in'] : null,
                'lang_out'   => isset($payload['lang_out']) ? mb_substr((string) $payload['lang_out'], 0, 16) : null,
                'text_out'   => isset($payload['text_out']) ? (string) $payload['text_out'] : null,
                'intent'     => isset($payload['intent']) ? mb_substr((string) $payload['intent'], 0, 64) : null,
                'kb_ids'     => is_array($payload['kb_ids'] ?? null) ? $payload['kb_ids'] : [],
                'providers'  => is_array($payload['providers'] ?? null) ? $payload['providers'] : null,
                'latency_ms' => is_array($payload['latency_ms'] ?? null) ? $payload['latency_ms'] : null,
            ]);
        } elseif ($eventType === 'knowledge_upsert' && !empty($payload['title']) && !empty($payload['content'])) {
            $lang = in_array($payload['lang'] ?? 'vi', ['vi', 'en', 'zh', 'ko', 'ja'], true) ? $payload['lang'] : 'vi';
            KnowledgeItem::updateOrCreate(
                [
                    'title' => mb_substr(trim((string) $payload['title']), 0, 200),
                    'lang'  => $lang,
                ],
                [
                    'category'  => mb_substr(trim((string) ($payload['category'] ?? 'edge_sync')), 0, 50),
                    'content'   => mb_substr(trim((string) $payload['content']), 0, 4000),
                    'keywords'  => isset($payload['keywords']) ? mb_substr(trim((string) $payload['keywords']), 0, 500) : null,
                    'is_active' => array_key_exists('is_active', $payload) ? (bool) $payload['is_active'] : true,
                ]
            );
        }

        $summary = mb_substr(json_encode($payload, JSON_UNESCAPED_UNICODE) ?: '', 0, 240);
        $ev = Event::create([
            'robot_id' => $robotId,
            'level'    => 'INFO',
            'code'     => 'OUTBOX_SYNC',
            'detail'   => "{$keyTag} {$eventType}: {$summary}",
        ]);

        return response()->json([
            'success' => true,
            'idempotency_key' => $key,
            'event_type' => $eventType,
            'deduplicated' => false,
            'event_id' => $ev->id,
        ], 201);
    }

    /**
     * API REST CRUD Kho tri thức cho công cụ tự động hóa.
     */
    public function apiStore(Request $request)
    {
        $validated = $request->validate([
            'category' => 'required|string|max:50',
            'lang' => 'required|in:vi,en,zh,ko,ja',
            'title' => 'required|string|max:200',
            'content' => 'required|string|max:4000',
            'keywords' => 'nullable|string|max:500',
            'is_active' => 'nullable|boolean',
        ]);

        $item = KnowledgeItem::create([
            'category' => trim($validated['category']),
            'lang' => $validated['lang'],
            'title' => trim($validated['title']),
            'content' => trim($validated['content']),
            'keywords' => isset($validated['keywords']) ? trim((string) $validated['keywords']) : null,
            'is_active' => array_key_exists('is_active', $validated) ? (bool) $validated['is_active'] : true,
        ]);

        return response()->json(['success' => true, 'item' => $item], 201);
    }

    public function apiUpdate(Request $request, int $id)
    {
        $item = KnowledgeItem::findOrFail($id);
        $validated = $request->validate([
            'category' => 'sometimes|required|string|max:50',
            'lang' => 'sometimes|required|in:vi,en,zh,ko,ja',
            'title' => 'sometimes|required|string|max:200',
            'content' => 'sometimes|required|string|max:4000',
            'keywords' => 'nullable|string|max:500',
            'is_active' => 'nullable|boolean',
        ]);

        $item->fill($validated);
        $item->save();

        return response()->json(['success' => true, 'item' => $item]);
    }

    public function apiDestroy(int $id)
    {
        $item = KnowledgeItem::findOrFail($id);
        $item->delete();

        return response()->json(['success' => true, 'deleted_id' => $id]);
    }
}
