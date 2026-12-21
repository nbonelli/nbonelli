# Bible — profil GitHub nbonelli

## But

Profil GitHub ultra-custom sur `nbonelli/nbonelli` : portrait ASCII animé de la PP, séparateurs en vagues ASCII, thème clair et sombre. Le lien do-the-git-thing reste. Sur desktop, la PP, le rôle et les missions sont à gauche ; stack, terminal, langues et projets à droite. Sur mobile, tout s’empile.

## Boucle

1. `python3 scripts/ascii_portrait.py --mode hero --out assets/hero.webp`
2. Relire le hero : visage lisible, eau, respiration, clin d'œil, reflet de montre, rotation du V.
3. `python3 scripts/build_profile_theme.py` pour logos clair/sombre, vagues, frappe WebP, cartes, heroes allégés.
4. Relire le README en local, puis publier.

## Vocabulaire accepté

- **Water** : ondulation + swirl sur l'eau, y compris à côté et sous le visage. Seul un halo de 2 px autour de la tête reste figé.
- **Respiration** : translation verticale de toute la figure, tête, cou, torse et ventre dans le même sens. L'eau de fond reste en place.
- **Clin d'œil** : les paupières ferment l'œil visible. Le sourcil (y ≤ 239) ne bouge pas.
- **Rotation du V** : rotation rigide autour du poignet. Les doigts gardent leur volume. Le masque prend la peau, la montre et un liseré fin, pas l'eau entre les doigts ni le costume.
- **ASCII couleur** : chaque cellule a un glyphe, rampe sans espace, Menlo.
- **Vague** : séparateur ASCII animé tiré de l’eau de la PP, même rampe et même warp que le hero. Versions dark et light.
- **Cloison** : `assets/waves/wave-v-{dark,light}.webp`, bande verticale entre les deux colonnes desktop. Sous 720 px de viewport, la même balise charge une petite vague horizontale.
- **Vague de section** : `assets/waves/wave-sm-3-{dark,light}.webp` en 720×60 en fin de page, et `wave-sm-left-{dark,light}.webp` en 400×60 entre identité et Missions. Chaque bande est un recadrage distinct du haut de la PP, eau seulement. Pas entre projets ni entre missions.
- **Logo dual** : `assets/logos/light/` et `assets/logos/dark/`, fond transparent.
- **Colonne gauche** : tableau `align="left"` avec la PP, le rôle, l’identité et les missions. Largeur 248 pour tenir dans le README GitHub dès 1024 px de viewport. GitHub ne permet pas de media query de layout.
- **Colonne droite** : tableau `align="left"` avec stack, terminal, langues et projets, largeur 188 pour rester à côté du flottant.
- **Missions** : une ligne par client, logo + nom + période, pour tenir dans la colonne GitHub mobile.
- **Frappe** : `typing.webp` et `terminal.webp` (plus les versions light) écrivent caractère par caractère. GitHub sert les SVG en `<img>`, donc le masque SMIL ne tient pas. Le curseur suit le texte déjà écrit. Une seule phrase est visible à la fois.

## Références

- Source : `assets/source/pp.jpg`
- Générateur hero : `scripts/ascii_portrait.py`
- Générateur thème : `scripts/build_profile_theme.py`
- Hero dark : `assets/hero.webp` (560×560, 9 frames)
- Hero light : `assets/hero-light.webp` (560×560, 9 frames, glyphes assombris)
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
| Taille d'export du hero | `HERO_EXPORT` puis `HERO_SIZE` (`560`) |
| Qualité WebP | `WEBP_QUALITY`, `HERO_Q_DARK`, `HERO_Q_LIGHT`, `WAVE_QUALITY` |
| Frames de vague | `WAVE_FRAMES` (`8`), `WAVE_MS` (`120`) |
| Motif de vague | `SECTION_WAVES` dans `scripts/build_profile_theme.py` |
| Cloison verticale | `DIVIDER_COLS`, `DIVIDER_ROWS`, `divider_source()` |
| Hauteur des vagues de section | `SMALL_ROWS` (`6`, soit 60 px) |
| Largeur des cartes projet | `CARD_W`, `CARD_H` dans `scripts/build_profile_theme.py` (`188×76`) |
| Largeur colonne droite | `width="188"` dans `README.md` |
