<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        if (!Schema::hasTable('turns')) {
            Schema::create('turns', function (Blueprint $table) {
                $table->id();
                $table->string('turn_uid', 40)->unique();
                $table->string('robot_id', 40)->index();
                $table->string('mode', 20)->default('qa');
                $table->string('lang_in', 16)->nullable();
                $table->text('text_in')->nullable();
                $table->string('lang_out', 16)->nullable();
                $table->text('text_out')->nullable();
                $table->string('intent', 64)->nullable();
                $table->json('kb_ids')->nullable();
                $table->json('providers')->nullable();
                $table->json('latency_ms')->nullable();
                $table->timestamp('created_at', 3)->useCurrent();

                $table->index('created_at');
            });
        }
    }

    public function down(): void
    {
        Schema::dropIfExists('turns');
    }
};
