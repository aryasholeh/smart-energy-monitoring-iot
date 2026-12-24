<?php

namespace App\Http\Controllers\Api;

use App\Http\Controllers\Controller;
use Illuminate\Http\Request;
use App\Models\SensorData;

class SensorController extends Controller
{
    public function store(Request $request)
    {
        $request->validate([
            'voltage' => 'required|numeric',
            'current' => 'required|numeric',
            'power' => 'required|numeric',
            'energy' => 'required|numeric'
        ]);
        SensorData::create([
            'voltage' => $request->voltage,
            'current' => $request->current,
            'power' => $request->power,
            'energy' => $request->energy
        ]);

        return response()->json([
            'message' => 'Data berhasil disimpan'
        ]);
    }
    public function index()
    {
        $data = SensorData::latest()->get();

        return response()->json($data);
    }
}