# «Ескі фото» — AI промпттары (ең аз бюджет, бет шынайы қалады)

**Нәтиже:** 9:16, 28,4 с, 7 клип × 5 с.
**Бюджет:** ≈ **$3**. Оның ішінде 6 сурет ≈ $0,30 және 7 видео × 5 с ≈ $2,50 (Kling 2.5 Turbo Pro).

## Беттің шынайы қалуы үшін 5 ереже
1. **Әр кадр Айдынның нақты суретінен жасалады** (reference image). Бетті модель «ойдан» жасамайды.
2. **Алдымен сурет, сосын видео.** Сурет жасалған соң бетті промо-суретпен салыстырасыз. Ұқсамаса, суретті қайта жасаңыз (≈$0,04). Видеоны қайта жасау ≈$0,35, сондықтан бұл кезең маңызды.
3. **Lip-sync жоқ.** AI-дың ерінмен ән айтуы бірден «AI» болып көрінеді. Айдын кадрда ән айтпайды: ойланып тұрады, қарайды, қолымен әрекет жасайды.
4. **Қозғалыс аз:** камера баяу, бет шамалы ғана қозғалады. Қозғалыс көп болған сайын бет көбірек өзгереді.
5. **Бет кадрда тым үлкен болмасын** (финалдан басқа). Орта және жартылай бүйірлік кадрлар ең тұрақты шығады.

## Құралдар
| Кезең | Модель (fal.ai) | Неге |
|---|---|---|
| Сурет (Айдынмен) | `fal-ai/flux-pro/kontext` (reference image) | Бетті сақтап, ортаны ауыстырады |
| Сурет (адамсыз) | `fal-ai/flux-pro/v1.1-ultra` | Тек 1-кадр үшін |
| Видео | `fal-ai/kling-video/v2.5-turbo/pro/image-to-video` | Арзан, бет тұрақты |

**Reference image:** промо-сурет (қара жылтыр күрткадағы, сұр фонда).
**Барлық суретте:** `aspect_ratio: 9:16`.

**Видеоның жалпы теріс промпты (negative prompt, барлық 7 клипке):**
```
face morphing, changing face, different person, distorted face, extra fingers, warped hands, lip sync, talking, singing, fast motion, jitter, text, watermark, logo, cartoon, 3d render, plastic skin, oversmoothed skin
```

---

## 1-кадр · 0,0–3,6 с · Қорап ашылады (адамсыз)
**Сурет (flux ultra):**
```
Vertical 9:16 cinematic film still, top-down close-up of an old wooden desk at night, a man's hands opening a worn cardboard box full of old printed family photographs, single warm tungsten desk lamp, cold blue moonlight from a window, dust in the light, deep shadows, Kodak Portra 400 film grain, shallow depth of field, realistic, no text.
```
**Видео:**
```
The hands slowly lift the lid and gently sift through the old photographs, dust floats in the lamp light, very slow subtle camera push-in. Realistic, calm, cinematic.
```

## 2-кадр · 3,6–7,2 с · Айдын фотоны қарайды
**Сурет (kontext + reference):**
```
Keep this exact man: identical face, eyes, nose, hairstyle and skin tone, do not change his identity. Place him sitting at an old wooden desk at night, three-quarter side view, wearing a plain dark sweater, holding a small old printed photograph and looking down at it with a quiet, nostalgic expression. Single warm desk lamp lighting his face from the side, cold blue moonlight from a window behind, dark room, cinematic film still, Kodak Portra grain, vertical 9:16, realistic.
```
**Видео:**
```
He looks at the photograph in his hands, slowly blinks, a faint sad smile, minimal movement. Very slow camera push-in. Face stays exactly the same. Realistic, cinematic.
```

## 3-кадр · 7,2–10,6 с · Фото жанданады
**Сурет (kontext + reference):**
```
Keep this exact man: identical face and hairstyle. Close-up of an old printed 10x15 photograph held between fingers above a wooden desk under a warm lamp. Inside the photograph: this man and a young woman with long dark hair seen from behind, walking together in an autumn park with golden leaves, early 2000s faded film colours, white photo border, slightly worn paper. Vertical 9:16, realistic, shallow depth of field.
```
**Видео:**
```
The camera slowly pushes into the photograph until it fills the frame, then the photo comes alive: golden leaves start falling and the couple begins to walk. Smooth, dreamy, realistic.
```

## 4-кадр · 10,6–14,1 с · Естелік (қайырма)
**Сурет (kontext + reference):**
```
Keep this exact man: identical face, hairstyle and skin tone. He walks in an autumn park alley at golden hour next to a young woman with long dark hair, she is seen from behind and her face is not visible, she pulls him by the hand and he laughs. Warm backlight from a low sun, falling golden leaves, early 2000s film look, soft light leaks, Kodak Gold grain, vertical 9:16, cinematic, realistic.
```
**Видео:**
```
Slow motion: they walk forward hand in hand, leaves fall around them, warm sun flares behind them, the camera slowly tracks backward in front of them. Her face stays hidden. Realistic, nostalgic.
```

## 5-кадр · 14,1–17,9 с · Ол басқа біреуге кетеді
**Сурет (kontext + reference):**
```
Keep this exact man: identical face and hairstyle. He stands still in the foreground of an autumn park alley, in sharp focus, looking past the camera with a sad expression. In the blurred background a young woman with long dark hair walks away from him toward another man's dark silhouette. Overcast fading light, desaturated colours, film grain, vertical 9:16, cinematic, realistic.
```
**Видео:**
```
In the background the woman slowly walks away and takes the other man's hand; in the foreground he stays still, only his eyes move slightly. The colours slowly fade toward grey. Minimal movement, realistic.
```

## 6-кадр · 17,9–24,8 с · Бөлмеге оралу (5 с клипті 7 с-қа баяулатамын)
**Сурет (kontext + reference):**
```
Keep this exact man: identical face and hairstyle. Night room, he sits back in a chair by the wooden desk, in a plain dark sweater, the old photograph lies face down on the desk in the foreground under a warm lamp, he looks toward a window with cold blue moonlight. Medium shot, cinematic, quiet, Kodak Portra grain, vertical 9:16, realistic.
```
**Видео:**
```
He slowly turns his head from the window toward the photograph on the desk, breathes out calmly. Very slow camera pull-back. Minimal movement, realistic.
```

## 7-кадр · 24,8–28,4 с · Финал (сурет жасалмайды — промо-суреттің өзі)
Беттің ең дәл ұқсауы үшін **промо-суретті тікелей** видеоға береміз. Монтажда сұр фонды күңгірттеп, жылы жарық пен түйіршік қосамын.
**Видео (image = промо-сурет):**
```
The man keeps his hand on his chest, smiles softly and slightly tilts his head, the rhinestones on his black jacket sparkle. Very slow camera push-in. Face stays exactly the same, minimal movement, realistic, studio light.
```
Финалдағы жазу монтажда қосылады: «Айдын Сәндібай — [ән аты] · Жақында».

---

## Тәртібі
1. Алдымен 6 суретті жасаңыз (1–6-кадрлар).
2. Әр суреттегі бетті промо-суретпен салыстырыңыз. Ұқсамағанын қайта жасаңыз.
3. Сосын 7 видеоны жасаңыз (5 с, `duration: "5"`).
4. Клиптерді маған жіберіңіз. Монтаж, түс, пленка түйіршігі, өту эффектілері, әнді қою және титр — бәрін өзім тегін жасаймын.

Мұны мен өзім де генерациялай аламын. Ол үшін промо-суретті осында файл етіп жіберсеңіз жеткілікті: fal кілті мен хосттары бұл ортада бапталған.

**Ескерту:** бұл видео Айдынның өз келісімімен жасалуы керек, себебі оның бейнесі қолданылады.
