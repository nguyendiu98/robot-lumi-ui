<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class Robot extends Model
{
    protected $fillable = [
        'robot_id',
        'name',
        'location',
        'online',
        'last_state',
        'last_seen_at',
    ];

    protected $casts = [
        'online' => 'boolean',
        'last_seen_at' => 'datetime',
    ];
}
