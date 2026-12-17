<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('translation_histories', function (Blueprint $table) {
            $table->id();
            $table->string('direction', 10)->index(); // 'en2id' or 'id2en'
            $table->text('source_text');
            $table->text('translated_text');
            $table->float('confidence')->default(0);
            $table->float('latency_ms')->default(0);
            $table->unsignedInteger('token_count')->default(0);
            $table->json('oov_tokens')->nullable();
            $table->json('attention_matrix')->nullable();
            $table->boolean('is_favorite')->default(false);
            $table->timestamps();
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('translation_histories');
    }
};
