<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class Turn extends Model
{
    public $timestamps = false;

    protected $fillable = [
        'turn_uid',
        'robot_id',
        'mode',
        'lang_in',
        'text_in',
        'lang_out',
        'text_out',
        'intent',
        'kb_ids',
        'providers',
        'latency_ms',
        'created_at',
    ];

    protected $casts = [
        'kb_ids' => 'array',
        'providers' => 'array',
        'latency_ms' => 'array',
        'created_at' => 'datetime',
    ];
}
