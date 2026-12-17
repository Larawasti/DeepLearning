"""
Curated + Compositional English <-> Indonesian Parallel Corpus Generator
Used to train the Seq2Seq LSTM + Luong Attention Neural Machine Translation model.
"""
# Skrip Python untuk menyusun, membersihkan, dan memformat pasangan kalimat Inggris–Indonesia.
import json
import random
from pathlib import Path

# 1. Curated natural sentences across diverse everyday & technical domains
CURATED_PAIRS = [
    # Greetings & Polite Expressions
    ("hello", "halo"),
    ("hi", "hai"),
    ("good morning", "selamat pagi"),
    ("good afternoon", "selamat siang"),
    ("good evening", "selamat sore"),
    ("good night", "selamat malam"),
    ("how are you", "apa kabar"),
    ("how are you today", "bagaimana kabarmu hari ini"),
    ("i am fine thank you", "saya baik terima kasih"),
    ("i am very well", "saya sangat baik"),
    ("nice to meet you", "senang bertemu denganmu"),
    ("thank you", "terima kasih"),
    ("thank you very much", "terima kasih banyak"),
    ("you are welcome", "sama sama"),
    ("please help me", "tolong bantu saya"),
    ("excuse me", "permisi"),
    ("i am sorry", "saya minta maaf"),
    ("no problem", "tidak masalah"),
    ("see you tomorrow", "sampai jumpa besok"),
    ("see you later", "sampai jumpa nanti"),
    ("have a nice day", "semoga harimu menyenangkan"),
    ("what is your name", "siapa nama kamu"),
    ("my name is andi", "nama saya andi"),
    ("where do you live", "di mana kamu tinggal"),
    ("i live in jakarta", "saya tinggal di jakarta"),
    ("i come from indonesia", "saya berasal dari indonesia"),
    ("do you speak english", "apakah kamu berbicara bahasa inggris"),
    ("i speak a little indonesian", "saya berbicara sedikit bahasa indonesia"),
    ("i do not understand", "saya tidak mengerti"),
    ("please speak slowly", "tolong berbicara dengan pelan"),
    ("could you repeat that", "bisakah kamu mengulangi itu"),

    # Technology, AI & Programming
    ("deep learning is a branch of artificial intelligence", "pembelajaran mendalam adalah cabang dari kecerdasan buatan"),
    ("this website translates english to indonesian", "situs web ini menerjemahkan bahasa inggris ke bahasa indonesia"),
    ("this application uses a neural network", "aplikasi ini menggunakan jaringan saraf tiruan"),
    ("lstm can remember long term context", "lstm dapat mengingat konteks jangka panjang"),
    ("backpropagation updates the model weights", "backpropagation memperbarui bobot model"),
    ("the developer writes clean php code", "pengembang menulis kode php yang bersih"),
    ("laravel is a popular php framework", "laravel adalah kerangka kerja php yang populer"),
    ("artificial intelligence helps humans solve problems", "kecerdasan buatan membantu manusia menyelesaikan masalah"),
    ("we train the model using training data", "kami melatih model menggunakan data pelatihan"),
    ("the computer processes data very fast", "komputer memproses data dengan sangat cepat"),
    ("she is building a modern web application", "dia sedang membangun aplikasi web yang modern"),
    ("please open the browser on your laptop", "silakan buka peramban di laptop kamu"),
    ("i need a fast internet connection", "saya membutuhkan koneksi internet yang cepat"),
    ("save the file before you close the program", "simpan berkas sebelum kamu menutup program"),
    ("the user interface is clean and friendly", "antarmuka pengguna bersih dan ramah"),
    ("machine translation connects people around the world", "penerjemahan mesin menghubungkan orang di seluruh dunia"),
    ("the server is running without any errors", "server berjalan tanpa kesalahan apa pun"),
    ("data security is very important today", "keamanan data sangat penting hari ini"),

    # Education & Work
    ("i am studying computer science at the university", "saya sedang belajar ilmu komputer di universitas"),
    ("the teacher explains the lesson clearly", "guru menjelaskan pelajaran dengan jelas"),
    ("students read books in the library", "siswa membaca buku di perpustakaan"),
    ("we have a meeting tomorrow morning", "kami memiliki rapat besok pagi"),
    ("she works hard every day", "dia bekerja keras setiap hari"),
    ("i am preparing for the final exam", "saya sedang bersiap untuk ujian akhir"),
    ("learning a new language takes time and practice", "belajar bahasa baru membutuhkan waktu dan latihan"),
    ("he writes a report in the office", "dia menulis laporan di kantor"),
    ("the project will be finished next week", "proyek akan selesai minggu depan"),
    ("reading books increases our knowledge", "membaca buku menambah pengetahuan kita"),
    ("can you help me with this homework", "bisakah kamu membantu saya dengan pekerjaan rumah ini"),
    ("the classroom is quiet and comfortable", "ruang kelas tenang dan nyaman"),

    # Daily Life, Family & Home
    ("i wake up early every morning", "saya bangun pagi setiap hari"),
    ("my mother cooks delicious food in the kitchen", "ibu saya memasak makanan lezat di dapur"),
    ("my father reads the newspaper after breakfast", "ayah saya membaca koran setelah sarapan"),
    ("we eat dinner together at home", "kami makan malam bersama di rumah"),
    ("the cat is sleeping on the sofa", "kucing sedang tidur di atas sofa"),
    ("i drink a cup of coffee every morning", "saya minum secangkir kopi setiap pagi"),
    ("she likes to listen to music while studying", "dia suka mendengarkan musik sambil belajar"),
    ("they are playing football in the park", "mereka sedang bermain sepak bola di taman"),
    ("i need to clean my room today", "saya perlu membersihkan kamar saya hari ini"),
    ("the house is very clean and tidy", "rumah ini sangat bersih dan rapi"),
    ("my brother goes to school by bicycle", "saudara laki laki saya pergi ke sekolah naik sepeda"),
    ("my sister loves painting beautiful flowers", "saudara perempuan saya suka melukis bunga yang indah"),

    # Food, Shopping & Travel
    ("i am hungry and want to eat fried rice", "saya lapar dan ingin makan nasi goreng"),
    ("this coffee tastes very good", "kopi ini terasa sangat enak"),
    ("how much does this book cost", "berapa harga buku ini"),
    ("the price is very affordable", "harganya sangat terjangkau"),
    ("where is the nearest train station", "di mana stasiun kereta terdekat"),
    ("i want to buy a ticket to bandung", "saya ingin membeli tiket ke bandung"),
    ("turn left at the next intersection", "belok kiri di persimpangan berikutnya"),
    ("turn right after the big bridge", "belok kanan setelah jembatan besar"),
    ("the hotel is near the beach", "hotel itu dekat dengan pantai"),
    ("we will travel to bali next month", "kami akan bepergian ke bali bulan depan"),
    ("please bring me a glass of water", "tolong bawakan saya segelas air"),
    ("this restaurant serves traditional indonesian food", "restoran ini menyajikan makanan tradisional indonesia"),

    # Weather, Time & Health
    ("today the weather is sunny and warm", "hari ini cuaca cerah dan hangat"),
    ("it is raining heavily outside", "di luar sedang hujan deras"),
    ("the sky is blue with white clouds", "langit biru dengan awan putih"),
    ("what time is it now", "jam berapa sekarang"),
    ("it is seven oclock in the evening", "sekarang pukul tujuh malam"),
    ("i have a headache and need to rest", "saya sakit kepala dan perlu istirahat"),
    ("drinking enough water is good for health", "minum cukup air baik untuk kesehatan"),
    ("regular exercise keeps the body healthy", "olahraga teratur menjaga tubuh tetap sehat"),
    ("yesterday was very cold", "kemarin sangat dingin"),
    ("tomorrow will be a better day", "besok akan menjadi hari yang lebih baik"),

    # Emotions & Opinions
    ("i am very happy today", "saya sangat senang hari ini"),
    ("she feels tired after a long trip", "dia merasa lelah setelah perjalanan panjang"),
    ("we are proud of our team", "kami bangga dengan tim kami"),
    ("this story is very interesting", "cerita ini sangat menarik"),
    ("that is a great idea", "itu adalah ide yang bagus"),
    ("i agree with your opinion", "saya setuju dengan pendapat kamu"),
    ("everything will be alright", "semuanya akan baik baik saja"),
    ("never give up on your dreams", "jangan pernah menyerah pada mimpimu"),
]

# 2. Compositional Grammar Builders so the LSTM learns word alignment & syntax reordering
SUBJECTS = [
    ("i", "saya"),
    ("you", "kamu"),
    ("we", "kami"),
    ("they", "mereka"),
    ("he", "dia"),
    ("she", "dia"),
    ("my friend", "teman saya"),
    ("the student", "siswa"),
    ("the teacher", "guru"),
    ("my brother", "saudara saya"),
]

MODALS_TENSES = [
    ("", ""),
    ("want to", "ingin"),
    ("need to", "perlu"),
    ("like to", "suka"),
    ("will", "akan"),
    ("can", "dapat"),
    ("must", "harus"),
    ("do not", "tidak"),
]

# Handle 3rd person singular agreement naturally in English
THIRD_PERSON = {"he", "she", "my friend", "the student", "the teacher", "my brother"}

TRANSITIVE_VERBS = [
    ("read", "reads", "membaca"),
    ("write", "writes", "menulis"),
    ("buy", "buys", "membeli"),
    ("bring", "brings", "membawa"),
    ("find", "finds", "menemukan"),
    ("study", "studies", "mempelajari"),
    ("build", "builds", "membangun"),
    ("use", "uses", "menggunakan"),
    ("translate", "translates", "menerjemahkan"),
    ("see", "sees", "melihat"),
    ("love", "loves", "menyukai"),
    ("make", "makes", "membuat"),
]

ADJECTIVE_NOUN_OBJECTS = [
    ("a new book", "buku baru"),
    ("an old book", "buku lama"),
    ("the red car", "mobil merah"),
    ("a big house", "rumah besar"),
    ("a clean website", "situs web yang bersih"),
    ("a good idea", "ide yang bagus"),
    ("a smart phone", "ponsel pintar"),
    ("the long letter", "surat panjang"),
    ("delicious food", "makanan lezat"),
    ("fresh water", "air segar"),
    ("hot coffee", "kopi panas"),
    ("cold tea", "teh dingin"),
    ("the fast computer", "komputer cepat"),
    ("an interesting story", "cerita menarik"),
    ("a difficult problem", "masalah sulit"),
    ("the simple code", "kode sederhana"),
    ("a beautiful picture", "gambar indah"),
    ("the important document", "dokumen penting"),
]

LOCATIONS = [
    ("", ""),
    ("at home", "di rumah"),
    ("at school", "di sekolah"),
    ("in the library", "di perpustakaan"),
    ("in the office", "di kantor"),
    ("in the garden", "di taman"),
    ("today", "hari ini"),
    ("every day", "setiap hari"),
    ("tomorrow", "besok"),
]

# Descriptive copula sentences ("the book is red" <-> "buku itu merah")
NOUNS_SINGULAR = [
    ("the book", "buku itu"),
    ("the house", "rumah itu"),
    ("the car", "mobil itu"),
    ("the website", "situs web itu"),
    ("the food", "makanan itu"),
    ("the coffee", "kopi itu"),
    ("the room", "kamar itu"),
    ("the computer", "komputer itu"),
    ("the problem", "masalah itu"),
    ("the weather", "cuaca itu"),
    ("this application", "aplikasi ini"),
    ("this city", "kota ini"),
]

PREDICATE_ADJECTIVES = [
    ("new", "baru"),
    ("clean", "bersih"),
    ("very clean", "sangat bersih"),
    ("big", "besar"),
    ("small", "kecil"),
    ("fast", "cepat"),
    ("good", "bagus"),
    ("very good", "sangat bagus"),
    ("beautiful", "indah"),
    ("expensive", "mahal"),
    ("cheap", "murah"),
    ("easy", "mudah"),
    ("difficult", "sulit"),
    ("important", "penting"),
    ("interesting", "menarik"),
    ("warm", "hangat"),
    ("cold", "dingin"),
    ("tidy", "rapi"),
]

SINGLE_WORDS_AND_PHRASES = [
    ("book", "buku"),
    ("water", "air"),
    ("food", "makanan"),
    ("house", "rumah"),
    ("school", "sekolah"),
    ("university", "universitas"),
    ("computer", "komputer"),
    ("language", "bahasa"),
    ("english", "bahasa inggris"),
    ("indonesian", "bahasa indonesia"),
    ("friend", "teman"),
    ("family", "keluarga"),
    ("mother", "ibu"),
    ("father", "ayah"),
    ("morning", "pagi"),
    ("afternoon", "siang"),
    ("evening", "sore"),
    ("night", "malam"),
    ("today", "hari ini"),
    ("tomorrow", "besok"),
    ("yesterday", "kemarin"),
    ("happy", "senang"),
    ("sad", "sedih"),
    ("tired", "lelah"),
    ("hungry", "lapar"),
    ("clean", "bersih"),
    ("beautiful", "indah"),
    ("fast", "cepat"),
    ("slow", "pelan"),
    ("big", "besar"),
    ("small", "kecil"),
    ("good", "bagus"),
    ("bad", "buruk"),
    ("new", "baru"),
    ("old", "lama"),
    ("yes", "ya"),
    ("no", "tidak"),
    ("please", "tolong"),
    ("love", "cinta"),
    ("work", "bekerja"),
    ("study", "belajar"),
    ("eat", "makan"),
    ("drink", "minum"),
    ("sleep", "tidur"),
    ("go", "pergi"),
    ("come", "datang"),
    ("help", "membantu"),
    ("read", "membaca"),
    ("write", "menulis"),
    ("speak", "berbicara"),
    ("listen", "mendengarkan"),
    ("understand", "mengerti"),
    ("translate", "menerjemahkan"),
    ("deep learning", "pembelajaran mendalam"),
    ("neural network", "jaringan saraf tiruan"),
    ("artificial intelligence", "kecerdasan buatan"),
]


def generate_corpus(seed: int = 42, compositional_limit: int = 1600):
    rng = random.Random(seed)
    seen = set()
    pairs = []

    def add_pair(en: str, id_text: str, category: str):
        en_clean = " ".join(en.strip().lower().split())
        id_clean = " ".join(id_text.strip().lower().split())
        if not en_clean or not id_clean:
            return
        key = (en_clean, id_clean)
        if key not in seen:
            seen.add(key)
            pairs.append({"en": en_clean, "id": id_clean, "category": category})

    # Always include all curated pairs and core vocabulary
    for en, id_text in CURATED_PAIRS:
        add_pair(en, id_text, "curated")

    for en, id_text in SINGLE_WORDS_AND_PHRASES:
        add_pair(en, id_text, "lexicon")

    # Noun-adjective phrases
    for en, id_text in ADJECTIVE_NOUN_OBJECTS:
        add_pair(en, id_text, "phrase")

    # Copula sentences: Subject is Adjective
    for en_n, id_n in NOUNS_SINGULAR:
        for en_a, id_a in PREDICATE_ADJECTIVES:
            add_pair(f"{en_n} is {en_a}", f"{id_n} {id_a}", "copula")
            add_pair(f"{en_n} is not {en_a}", f"{id_n} tidak {id_a}", "copula_neg")

    # Progressive ("is/am/are + verb-ing") & Simple Modal/Tense compositional sentences
    compositional_candidates = []
    for en_s, id_s in SUBJECTS:
        is_third = en_s in THIRD_PERSON
        for en_m, id_m in MODALS_TENSES:
            for en_v_base, en_v_3rd, id_v in TRANSITIVE_VERBS:
                for en_obj, id_obj in ADJECTIVE_NOUN_OBJECTS:
                    for en_loc, id_loc in LOCATIONS:
                        if en_m == "":
                            en_verb = en_v_3rd if is_third else en_v_base
                            en_sent = f"{en_s} {en_verb} {en_obj} {en_loc}".strip()
                            id_sent = f"{id_s} {id_v} {id_obj} {id_loc}".strip()
                        elif en_m == "do not":
                            aux = "does not" if is_third else "do not"
                            en_sent = f"{en_s} {aux} {en_v_base} {en_obj} {en_loc}".strip()
                            id_sent = f"{id_s} tidak {id_v} {id_obj} {id_loc}".strip()
                        else:
                            if is_third and en_m in {"want to", "need to", "like to"}:
                                en_mod = en_m.replace(" to", "s to")
                            else:
                                en_mod = en_m
                            en_sent = f"{en_s} {en_mod} {en_v_base} {en_obj} {en_loc}".strip()
                            id_sent = f"{id_s} {id_m} {id_v} {id_obj} {id_loc}".strip()
                        compositional_candidates.append((en_sent, id_sent))

    rng.shuffle(compositional_candidates)
    for en_sent, id_sent in compositional_candidates[:compositional_limit]:
        add_pair(en_sent, id_sent, "compositional")

    # Question patterns
    for en_obj, id_obj in ADJECTIVE_NOUN_OBJECTS:
        for en_v_base, _, id_v in TRANSITIVE_VERBS[:6]:
            add_pair(f"do you {en_v_base} {en_obj}", f"apakah kamu {id_v} {id_obj}", "question")
            add_pair(f"can you {en_v_base} {en_obj}", f"bisakah kamu {id_v} {id_obj}", "question")
            add_pair(f"why do you {en_v_base} {en_obj}", f"mengapa kamu {id_v} {id_obj}", "question")

    return pairs


if __name__ == "__main__":
    corpus = generate_corpus()
    out_path = Path(__file__).parent / "corpus.json"
    out_path.write_text(json.dumps(corpus, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Generated {len(corpus)} parallel EN-ID pairs -> {out_path}")
