<?php

namespace Tests\Feature;

use App\Models\TranslationHistory;
use App\Services\DeepLearning\LstmTranslatorService;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

class TranslatorTest extends TestCase
{
    use RefreshDatabase;

    public function test_homepage_loads_cleanly(): void
    {
        $response = $this->get('/');

        $response->assertStatus(200);
        $response->assertSee('NusaNeural Translate');
        $response->assertSee('Seq2Seq LSTM Encoder');
    }

    public function test_en_to_id_and_id_to_en_lstm_translation_endpoints(): void
    {
        $service = app(LstmTranslatorService::class);
        $this->assertTrue($service->isModelReady(), 'LSTM model weights should exist.');

        // EN -> ID
        $resEn = $this->postJson('/api/translate', [
            'text' => 'Good morning! How are you today?',
            'direction' => 'en2id',
        ]);
        $resEn->assertStatus(200)->assertJson(['ok' => true]);
        $translatedEn = strtolower($resEn->json('result.translated_text'));
        $this->assertStringContainsString('selamat pagi', $translatedEn);
        $this->assertGreaterThan(50, $resEn->json('result.confidence'));

        // ID -> EN
        $resId = $this->postJson('/api/translate', [
            'text' => 'Selamat pagi! Apa kabar hari ini?',
            'direction' => 'id2en',
        ]);
        $resId->assertStatus(200)->assertJson(['ok' => true]);
        $translatedId = strtolower($resId->json('result.translated_text'));
        $this->assertStringContainsString('good morning', $translatedId);

        // History saved in SQLite
        $this->assertSame(2, TranslationHistory::count());
    }

    public function test_history_favorite_and_delete_endpoints(): void
    {
        $item = TranslationHistory::create([
            'direction' => 'en2id',
            'source_text' => 'thank you',
            'translated_text' => 'Terima kasih',
            'confidence' => 98.5,
            'latency_ms' => 12.1,
            'token_count' => 2,
            'is_favorite' => false,
        ]);

        $this->patchJson("/api/history/{$item->id}/favorite")
            ->assertStatus(200)
            ->assertJsonPath('item.is_favorite', true);

        $this->getJson('/api/history?favorites=1')
            ->assertStatus(200)
            ->assertJsonCount(1, 'items');

        $this->deleteJson("/api/history/{$item->id}")
            ->assertStatus(200)
            ->assertJson(['ok' => true]);

        $this->assertSame(0, TranslationHistory::count());
    }

    public function test_validation_rejects_empty_text_or_invalid_direction(): void
    {
        $this->postJson('/api/translate', [
            'text' => '',
            'direction' => 'en2id',
        ])->assertStatus(422);

        $this->postJson('/api/translate', [
            'text' => 'hello',
            'direction' => 'fr2en',
        ])->assertStatus(422);
    }
}
