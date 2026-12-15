<?php

namespace Database\Seeders;

use Illuminate\Database\Seeder;
use App\Models\Robot;

class DatabaseSeeder extends Seeder
{
    public function run(): void
    {
        // Khởi tạo thông tin robot mặc định
        Robot::updateOrCreate(
            ['robot_id' => 'lumi-01'],
            [
                'name' => 'Robot Lumi (Campus Greeter)',
                'location' => 'Sảnh chính Tòa A1',
                'online' => false,
                'last_state' => 'IDLE'
            ]
        );

        // Nạp tri thức đại học
        $this->call(KnowledgeSeeder::class);
    }
}
