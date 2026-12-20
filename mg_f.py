import numpy as np
from constants import *
tabl = {
    'A': 9, 'A#': 10, 'B': 11,
    'C': 0, 'C#': 1, 'D': 2,
    'D#': 3, 'E': 4, 'F': 5,
    'F#': 6, 'G': 7, 'G#': 8,
    'РЎ': 0, 'B#': 0
}

def durat(dlit: float, bpm: float, raz: int):
    """Возвращает итоговую длину массива в семплах"""
    dln = (((60 * raz) / bpm) / dlit) * 1000
    return dln

def hz(nota: str, octava: int):
    """Возвращает частоту ноты"""
    if nota == 'O':
        gerz = 0
    else:
        i = octava * 12 + tabl[nota]
        gerz = 440 * (2 ** ((i - 57) / 12))
    return gerz

def high_pass_filter(x, cutoff_hz: float, sample_rate: int):
    """Простой High-Pass фильтр (срезает низкие частоты)"""
    # Коэффициент зависит от частоты среза
    alpha = np.exp(-2 * np.pi * cutoff_hz / sample_rate)
    y = np.zeros_like(x)
    if len(x) > 0:
        y[0] = x[0]
        for i in range(1, len(x)):
            y[i] = alpha * y[i - 1] + alpha * (x[i] - x[i - 1])
    return y

def low_pass_filter(x, cutoff_hz: float, sample_rate: int):
    """Простой Low-Pass фильтр (срезает высокие частоты)"""
    alpha = 1 / (1 + 2 * np.pi * cutoff_hz * (1 / sample_rate))
    y = np.zeros_like(x)
    if len(x) > 0:
        y[0] = x[0]
        for i in range(1, len(x)):
            y[i] = alpha * x[i] + (1 - alpha) * y[i - 1]
    return y

def saw(array, frequency):
    """Возвращает массив в форме пилы"""
    new_array = []
    phase = frequency * array;
    wave = 2 * (phase - np.floor(phase + 0.5))
    new_array.append(wave)
    return new_array

def generate_note(frequency: float, duration, sample_rate=SAMPLE_RATE, mode = int(input('wave\'s modes:\nsin = 1\ncos = 2\nsaw = 3\nsquare = 4\ntriangle = 5\n--->')), gain = int(input(f'gain--->'))):
    """Собирает ноту нужной частоты, длительности и обработки"""
    num_samples = int(sample_rate * duration)
    t = np.linspace(0, duration, num_samples, endpoint=False)

    if frequency == 0:
        return np.zeros(num_samples)

    x = 2 * np.pi * frequency * t
    if mode == 1:
        wave = np.sin(x)
    elif mode == 2:
        wave = np.cos(x)
    elif mode == 3:
        wave = saw(x, frequency)
    elif mode == 4:
        wave = np.sign(np.sin(x))
    elif mode == 5:
        wave = (2 / math.pi) * np.arcsin(np.sin(x))
    else:
        print('Нука перевведи циферку нормально')

    if gain != 1:
        wave = np.tanh(gain * wave)  # Делаем джджджжжжжжжжжж через гиперболический тангенс

        max_val = np.max(np.abs(wave))  # Ограничиваем, чтобы не клиппировало
        if max_val > 0:
            wave = wave / max_val

    # А. Срезаем низ (High Pass ~100Hz) - убирает гул
    wave = high_pass_filter(wave, 100, sample_rate)

    # Б. Поднимаем середину (Mid Boost)
    window_size = int(sample_rate / 1000) * 5  # Окно около 5-10 мс для сглаживания
    if window_size % 2 == 0: window_size += 1

    smoothed = np.convolve(wave, np.ones(window_size) / window_size, mode='same')
    mid_boost_factor = 1.4  # Насколько сильно поднимаем середину (1.0 = нет эффекта)
    wave = wave + mid_boost_factor * (wave - smoothed)

    # В. Срезаем верх (Low Pass ~6000Hz) - убирает цифровое шипение
    wave = low_pass_filter(wave, 6000, sample_rate)

    # Нормализуем после всех обработок, чтобы не было клиппинга
    max_val = np.max(np.abs(wave))
    if max_val > 0.1:  # Защита от деления на ноль или слишком тихий звук
        wave = wave / max_val

    attack_samples = int(ADSR_ATTACK * sample_rate)
    decay_samples = int(ADSR_DECAY * sample_rate)
    release_samples = int(ADSR_RELEASE * sample_rate)

    envelope = np.ones(num_samples)

    # Stage 1: Attack (0 -> max)
    if attack_samples > 0:
        envelope[:attack_samples] = np.linspace(0, 1, attack_samples)

    # Stage 2: Decay (max -> sustain)
    if decay_samples > 0:
        start_idx = attack_samples
        end_idx = start_idx + decay_samples
        if end_idx <= num_samples:
            envelope[start_idx:end_idx] = np.linspace(1, ADSR_SUSTAIN, decay_samples)
        else:
            # Если нота слишком короткая, плавно идём от 1 до sustain до конца
            envelope[start_idx:] = np.linspace(1, ADSR_SUSTAIN, num_samples - start_idx)

    # Stage 3: Sustain (держим sustain до начала Release)
    sustain_start = attack_samples + decay_samples
    if sustain_start < num_samples:
        envelope[sustain_start:] = ADSR_SUSTAIN

    # Stage 4: Release (sustain -> 0)
    # Release начинается в конце ноты и должен уйти в ноль.
    # Но у нас нота уже имеет фиксированную длительность, поэтому Release делаем внутри неё.
    # Если нота короче, чем Attack+Decay+Release, делаем упрощённо.
    release_start = max(0, num_samples - release_samples)
    if release_start < num_samples:
        release_len = num_samples - release_start
        envelope[release_start:] = np.linspace(envelope[release_start - 1] if release_start > 0 else ADSR_SUSTAIN, 0.0,
                                               release_len)

    return wave * envelope

    envelope = np.ones(num_samples)
    if num_samples > (attack_samples + release_samples):
        envelope[:attack_samples] = np.linspace(0, 1, attack_samples)
        envelope[-release_samples:] = np.linspace(1, 0, release_samples)
    else:
        envelope = np.linspace(1, 0, num_samples)

    return wave * envelope


def create_melody(melody_score, sample_rate=SAMPLE_RATE):
    """Собирает из нот мелодию"""
    full_track = np.array([], dtype=np.float32)

    for note_name, beats in melody_score:
        duration = beats
        freq = note_name

        note_wave = generate_note(freq, duration, sample_rate)
        full_track = np.concatenate((full_track, note_wave))

    return full_track
