<?php

use App\Http\Controllers\TranslatorController;
use Illuminate\Support\Facades\Route;

Route::get('/', [TranslatorController::class, 'index'])->name('translator.index');

Route::prefix('api')->group(function () {
    Route::post('/translate', [TranslatorController::class, 'translate'])->name('api.translate');
    Route::get('/history', [TranslatorController::class, 'history'])->name('api.history.index');
    Route::patch('/history/{history}/favorite', [TranslatorController::class, 'toggleFavorite'])->name('api.history.favorite');
    Route::delete('/history/{history}', [TranslatorController::class, 'destroyHistory'])->name('api.history.destroy');
    Route::delete('/history', [TranslatorController::class, 'clearHistory'])->name('api.history.clear');
    Route::get('/model-metrics', [TranslatorController::class, 'modelMetrics'])->name('api.model.metrics');
});
