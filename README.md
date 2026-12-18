<img width="1453" height="877" alt="Screenshot 2026-12-18 194038" src="https://github.com/user-attachments/assets/5c559bf6-c74c-42d9-9648-735383cf14d7" />
# 3D-Dungeon-Vault

3D dungeon vault game built with Python and OpenGL/GLUT: collect relics, unlock the portal, stun or evade patrolling sentinels, and clear all 3 stages.

## Team & Feature Ownership
- **Kazi Arafat Bin Ibrahim** — 3D Arena & Stage Architecture, Boundary Sightline Cutout, FP/TP Camera System, 3D Entities & Visual FX
- **SK Mohsen** — Movement/Dash/Combat, Relics & Pickups (Anti-Waste), Multi-Stage Progression & States, Score Integrity & Combo
- **Muntasir Mubeen** — Sentinel AI & Anti-Clumping, Graph-Based Patrol Navigation, Cheat/Auto-Play & Clean Reset, 2D HUD/Radar & Input Guard

## Setup & Run
```bash
pip install -r requirements.txt
python 3D-Dungeon-Vault-Team.py




Controls
Move / Turn: W/S (forward/back), A/D (turn), Q/E (strafe in First-Person only)

Shoot: F or Left Click

Dash: Right Click

Camera: V (FP/TP toggle), Arrow Keys (TP yaw/height), - / = (TP zoom)

Modes & Flow: C (Cheat/Auto-Play), P (Pause/Resume), R (Reset), ESC (Exit)
