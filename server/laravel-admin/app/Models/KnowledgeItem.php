<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class KnowledgeItem extends Model
{
    protected $fillable = [
        'category',
        'lang',
        'title',
        'content',
        'keywords',
        'is_active',
    ];

    protected $casts = [
        'is_active' => 'boolean',
    ];
}
