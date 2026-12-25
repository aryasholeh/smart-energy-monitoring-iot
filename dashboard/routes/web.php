<?php

use Illuminate\Support\Facades\Route;
use App\Http\Controllers\DashboardController;

/*
|--------------------------------------------------------------------------
| Web Routes
|--------------------------------------------------------------------------
|
| Here is where you can register web routes for your application. These
| routes are loaded by the RouteServiceProvider within a group which
| contains the "web" middleware group. Now create something great!
|
*/

Route::get('/dashboard', [DashboardController::class, 'index']);

Route::get('/dashboard/predict-energy', [DashboardController::class, 'predictEnergy']);

// V8 Energy Prediction Routes

Route::get('/dashboard/predict-energy-v8',
    [DashboardController::class, 'predictEnergyV8']);

Route::get('/dashboard/v8/sessions/active',
    [DashboardController::class, 'activeSessionV8']);

Route::post('/dashboard/v8/sessions/start',
    [DashboardController::class, 'startSessionV8']);

Route::post('/dashboard/v8/sessions/{sessionId}/close',
    [DashboardController::class, 'closeSessionV8'])
    ->whereNumber('sessionId');

