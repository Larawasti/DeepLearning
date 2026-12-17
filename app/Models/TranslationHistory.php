<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class TranslationHistory extends Model
{
    protected $fillable = [
        'direction',
        'source_text',
        'translated_text',
        'confidence',
        'latency_ms',
        'token_count',
        'oov_tokens',
        'attention_matrix',
        'is_favorite',
    ];

    protected $casts = [
        'confidence' => 'float',
        'latency_ms' => 'float',
        'token_count' => 'integer',
        'oov_tokens' => 'array',
        'attention_matrix' => 'array',
        'is_favorite' => 'boolean',
    ];
}
