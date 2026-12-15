<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        if (!Schema::hasTable('robots')) {
            Schema::create('robots', function (Blueprint $table) {
                $table->id();
                $table->string('robot_id', 40)->unique();
                $table->string('name', 100)->nullable();
                $table->string('location', 150)->nullable();
                $table->boolean('online')->default(false);
                $table->string('last_state', 40)->nullable();
                $table->dateTime('last_seen_at')->nullable();
                $table->timestamps();
            });
        }
    }

    public function down(): void
    {
        Schema::dropIfExists('robots');
    }
};
