# Bible — profil GitHub nbonelli

## But

Profil GitHub ultra-custom sur `nbonelli/nbonelli` : portrait ASCII animé de la PP, séparateurs en vagues ASCII, thème clair et sombre. Le lien do-the-git-thing reste. Sur desktop large, la PP, le rôle et les missions sont à gauche ; stack, terminal, langues et projets à droite. Sous 1280 px, tout s’empile à la même largeur.

## Boucle

1. `python3 scripts/ascii_portrait.py --mode hero --out /tmp/hero-src.webp`
2. Relire le hero : visage lisible, eau, respiration, clin d'œil, reflet de montre, rotation du V.
3. `python3 scripts/build_profile_theme.py` pour logos, vagues, frappe, cartes. Puis `export_heroes(Path("/tmp/hero-src.webp"))`.
4. Relire le README en local, puis publier.

## Design system

- **Largeurs en pixels** : tableaux `360` et `340`, images en pixels. Sur GitHub, `width="100%"` dans un tableau élargit le tableau à tout le README et casse les 2 colonnes.
- **Mobile** : GitHub applique `max-width: 100%` aux tableaux et aux images, donc les blocs se réduisent ensemble. Les images à largeur fixe n’ont pas de `height`, sinon GitHub garde la hauteur et étire le dessin.
- **Desktop 2 colonnes** : à partir de 1198 px, `356 + 68 + 340` tient dans le README. La cloison verticale commence à 1198 px.
- **Bordures** : uniquement celles des tableaux GitHub. Les deux blocs ont la même largeur quand ils s’empilent.
- **Vague de section** : hauteur 40 px (`SMALL_ROWS = 4`). `wave-sm-2` a 16 px de fond en bas pour équilibrer la marge GitHub.
- **Cloison** : verticale à partir de 1198 px, 8 colonnes ASCII, hauteur calée sur la colonne droite. GitHub ajoute 20 px de padding à droite. `356 + 68 + 340` doit rester ≤ la largeur du README. En dessous, vague horizontale `wave-sm-2`. Pas de vague après Projects.
- **Cloison et thème GitHub** : GitHub ne réécrit que `prefers-color-scheme: light` et `prefers-color-scheme: dark` avec l’espace. Les sources étroites s’écrivent sans espace, sinon GitHub retire `max-width`. Un `max-width` sans thème charge la vague sombre en mode clair. Les fragments `#gh-*-mode-only` ne masquent pas une image placée dans `<picture>`.
- **Terminal** : l’image zsh mène à `https://www.skills.sh/nbonelli/do-the-git-thing`.
- **Bordures de tableau** : GitHub les impose en CSS. `border="0"` est retiré.

## Vocabulaire accepté

- **Water** : ondulation + swirl sur l'eau, y compris à côté et sous le visage. Seul un halo de 2 px autour de la tête reste figé.
- **Respiration** : translation verticale de toute la figure, tête, cou, torse et ventre dans le même sens. L'eau de fond reste en place.
- **Clin d'œil** : les paupières ferment l'œil visible. Le sourcil (y ≤ 239) ne bouge pas.
- **Rotation du V** : rotation rigide autour du poignet. Les doigts gardent leur volume. Le masque prend la peau, la montre et un liseré fin, pas l'eau entre les doigts ni le costume.
- **ASCII couleur** : chaque cellule a un glyphe, rampe sans espace, Menlo.
- **Vague** : séparateur ASCII animé tiré de l’eau de la PP, même rampe et même warp que le hero. Versions dark et light.
- **Missions** : une ligne par client, logo + nom + période.
- **Frappe** : `typing.webp` et `terminal.webp` écrivent caractère par caractère. Une seule phrase est visible à la fois.

## Références

- Source : `assets/source/pp.jpg`
- Générateur hero : `scripts/ascii_portrait.py`
- Générateur thème : `scripts/build_profile_theme.py`
- Hero dark : `assets/hero.webp` (640×640, 12 frames)
- Hero light : `assets/hero-light.webp` (640×640, 12 frames, glyphes colorés, WebP sans perte pour garder la teinte)
- Badge : `assets/badges/claude-foundations.webp` (108×108, affiché 36)

## Carte

| Ce qu'on règle | Constante |
| --- | --- |
| Force de l'eau | `WATER_AMP`, `WATER_SWIRL` |
| Amplitude de respiration | `BREATH_PX` |
| Angle du poignet | `WRIST_DEG`, pivot `WRIST_PIVOT` |
| Boîte de l'œil | `WINK_X0`, `WINK_X1`, `WINK_BROW_MAX_Y` |
| Halo tête pendant l'eau | `HEAD_HALO`, boîte `HEAD_*` |
| Halo du corps pendant la respiration | `BODY_HALO` |
| Taille d'export du hero | `HERO_SIZE` (`640`), `HERO_FRAMES` (`12`) |
| Qualité WebP | `HERO_Q_DARK`, `HERO_Q_LIGHT`, `WAVE_QUALITY` |
| Frames de vague | `WAVE_FRAMES` (`8`), `WAVE_MS` (`120`) |
| Motif de vague | `SECTION_WAVES` dans `scripts/build_profile_theme.py` |
| Cloison verticale | `DIVIDER_COLS`, `DIVIDER_ROWS`, `divider_source()` |
| Hauteur des vagues de section | `SMALL_ROWS` (`4`, soit 40 px) |
| Largeur des cartes projet | `CARD_W`, `CARD_H` (`640×112`, affichées 312 px) |
| Largeur des colonnes | `width="360"` et `width="340"` dans `README.md` |
