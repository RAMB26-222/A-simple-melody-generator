import numpy as np
import matplotlib.pyplot as plt
from scipy.io import wavfile
import sounddevice as sd

from mg_f import *

if __name__ == "__main__":
    # Закидываем файлик с нотами в программу
    name = str(input('file\'s name, pls\n--->'))
    file = open(name)
    temp, raz = map(int, file.readline().rstrip('\n')[:-2].split())
    my_song = []
    for line in file:
        stroka = line.rstrip('\n')
        nota, octava, dlit = stroka.split()
        octava = int(octava)
        dlit = float(dlit)
        a = hz(nota, octava)
        b = round(durat(dlit, temp, raz))
        my_song.append((a, b / 1000))

    print("Генерируем мелодию...")
    audio_data = create_melody(my_song)

    # Нормализация громкости
    audio_data = audio_data / np.max(np.abs(audio_data))

    # Воспроизведение звука динамиков через Python
    print("Воспроизводим мелодию...")
    sd.play(audio_data, SAMPLE_RATE)
    sd.wait()  # Ожидаем окончания проигрывания
    print("Воспроизведение завершено!")

    # Сохранение в WAV-файл (формат 16-бит PCM)
    audio_int16 = (audio_data * 32767).astype(np.int16)
    output_filename = f"{name}.wav"
    wavfile.write(output_filename, SAMPLE_RATE, audio_int16)
    print(f"Мелодия сохранена в файл: {output_filename}")
    print("Строим график осциллограммы...")

    plt.figure(figsize=(12, 6))
    zoom_samples = int(SAMPLE_RATE * 0.5)
    plt.subplot(2, 1, 1)
    plt.plot(np.linspace(0, 0.5, zoom_samples), audio_data[:zoom_samples], color="b")
    plt.xlabel("Время (с)")
    plt.ylabel("Амплитуда")
    plt.grid(True, linestyle="--", alpha=0.6)
    plt.title("Осциллограмма сгенерированной мелодии (фрагмент)")

    plt.subplot(2, 1, 2)
    samples_to_show = min(len(audio_data), int(SAMPLE_RATE * 0.05))
    time_axis = (np.arange(samples_to_show) / SAMPLE_RATE * 1000)
    plt.plot(time_axis, audio_data[:samples_to_show], color="navy")
    plt.xlabel("Время (мс)")
    plt.ylabel("Амплитуда")
    plt.grid(True, linestyle="--", alpha=0.6)
    plt.title("Фрагмент волны")

    plt.tight_layout()
    plt.savefig(f"{name}.png", dpi=300)
    plt.show()
    print("График сохранен в файл: waveform.png")
