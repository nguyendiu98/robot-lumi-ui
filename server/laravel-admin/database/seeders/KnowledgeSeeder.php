<?php

namespace Database\Seeders;

use Illuminate\Database\Seeder;
use App\Models\KnowledgeItem;

class KnowledgeSeeder extends Seeder
{
    /**
     * Nạp dữ liệu tri thức đại học từ tệp data/kb_seed.csv vào MySQL.
     */
    public function run(): void
    {
        $csvPath = base_path('../../data/kb_seed.csv');
        if (!file_exists($csvPath)) {
            $csvPath = base_path('../data/kb_seed.csv');
        }

        if (!file_exists($csvPath)) {
            $this->command?->warn("Không tìm thấy tệp kb_seed.csv tại {$csvPath}");
            return;
        }

        $handle = fopen($csvPath, 'r');
        if (!$handle) {
            return;
        }

        $header = fgetcsv($handle);
        $count = 0;

        while (($row = fgetcsv($handle)) !== false) {
            if (count($row) < 5) {
                continue;
            }
            $category = trim(ltrim((string) $row[0], "\xEF\xBB\xBF"));
            if ($category === '') {
                continue;
            }

            KnowledgeItem::updateOrCreate(
                [
                    'category' => $category,
                    'lang'     => trim((string) $row[1]),
                    'title'    => trim((string) $row[2]),
                ],
                [
                    'content'   => trim((string) $row[3]),
                    'keywords'  => trim((string) ($row[4] ?? '')),
                    'is_active' => isset($row[5]) ? (bool) intval($row[5]) : true,
                ]
            );
            $count++;
        }
        fclose($handle);

        $this->command?->info("Đã nạp thành công {$count} mục tri thức vào bảng knowledge_items.");
    }
}
