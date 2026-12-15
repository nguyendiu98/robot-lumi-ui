<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        if (!Schema::hasTable('events')) {
            Schema::create('events', function (Blueprint $table) {
                $table->id();
                $table->string('robot_id', 40);
                $table->string('level', 10);
                $table->string('code', 40)->nullable();
                $table->text('detail')->nullable();
                $table->timestamp('created_at')->useCurrent();

                $table->index(['robot_id', 'created_at']);
            });
        }
    }

    public function down(): void
    {
        Schema::dropIfExists('events');
    }
};
