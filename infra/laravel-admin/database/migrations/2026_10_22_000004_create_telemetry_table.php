<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        if (!Schema::hasTable('telemetry')) {
            Schema::create('telemetry', function (Blueprint $table) {
                $table->id();
                $table->string('robot_id', 40);
                $table->decimal('cpu_temp_c', 5, 2)->nullable();
                $table->decimal('cpu_pct', 5, 2)->nullable();
                $table->decimal('ram_pct', 5, 2)->nullable();
                $table->smallInteger('wifi_dbm')->nullable();
                $table->unsignedInteger('uptime_s')->nullable();
                $table->timestamp('created_at')->useCurrent();

                $table->index(['robot_id', 'created_at']);
            });
        }
    }

    public function down(): void
    {
        Schema::dropIfExists('telemetry');
    }
};
