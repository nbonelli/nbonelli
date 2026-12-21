# Bible — profil GitHub nbonelli

## But

Profil GitHub ultra-custom sur `nbonelli/nbonelli` : portrait ASCII animé de la PP, séparateurs en vagues ASCII, thème clair et sombre. Le lien do-the-git-thing reste. Sur desktop large, la PP, le rôle et les missions sont à gauche ; stack, terminal, langues et projets à droite. Sous 1280 px, tout s’empile à la même largeur.

## Boucle

1. `python3 scripts/ascii_portrait.py --mode hero --out /tmp/hero-src.webp`
2. Relire le hero : visage lisible, eau, respiration, clin d'œil, reflet de montre, rotation du V.
3. `python3 scripts/build_profile_theme.py` pour logos, vagues, frappe, cartes. Puis `export_heroes(Path("/tmp/hero-src.webp"))`.
4. Relire le README en local, puis publier.

## Design system

- **Largeur unique empilée** : les deux tableaux font `356`. Sous ~390 px, GitHub les plafonne à 100 %. Les images de contenu sont en `width="100%"`.
- **Desktop 2 colonnes** : à partir de 1280 px, `356 + cloison + 356` tient dans le README.
- **Bordures** : uniquement celles des tableaux GitHub. Les deux blocs ont la même largeur quand ils s’empilent.
- **Vague de section** : hauteur 40 px (`SMALL_ROWS = 4`). Mobile 400 px de large, desktop footer 720 px.
- **Cloison** : verticale seulement à partir de 1280 px. En dessous, vague horizontale `wave-sm-2`.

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
- Hero light : `assets/hero-light.webp` (640×640, 12 frames, glyphes assombris)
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
| Largeur des cartes projet | `CARD_W`, `CARD_H` (`640×112`, affichées 100 %) |
| Largeur des colonnes | `width="356"` dans `README.md` |
