<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;
use Illuminate\Support\Facades\DB;

return new class extends Migration
{
    public function up(): void
    {
        if (!Schema::hasTable('knowledge_items')) {
            Schema::create('knowledge_items', function (Blueprint $table) {
                $table->id();
                $table->string('category', 50)->index();
                $table->string('lang', 8)->index();
                $table->string('title', 200);
                $table->text('content');
                $table->string('keywords', 500)->nullable();
                $table->boolean('is_active')->default(true);
                $table->timestamps();
            });

            // Ngram fulltext index cho tiếng Việt, Anh, Nhật, Hàn theo tài liệu 09
            if (config('database.default') === 'mysql') {
                DB::statement('ALTER TABLE knowledge_items ADD FULLTEXT ft_kb(title, content, keywords) WITH PARSER ngram');
            }
        }
    }

    public function down(): void
    {
        Schema::dropIfExists('knowledge_items');
    }
};
