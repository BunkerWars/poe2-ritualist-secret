# PoE2 Ritualist hidden notable: Devotion to the King / Queen's Procession

Datamined from the Path of Exile 2 client (`Content.ggpk`, patch 1.0). Everything here is **theorycraft and untested in game** unless stated otherwise.

The site is a single static `index.html`, deployed on Vercel with no build step. It has the unlock path, all 40 gem levels, a calculator, the ascendancy path cost, the build plan, gear and DPS notes, and the PoB code with a copy button.

## Summary
- **Devotion to the King** is a quest-flag-gated Ritualist notable (`AscendancyHuntress3HiddenNotableUnlocked`). It grants **Queen's Procession**: while active, Sprinting turns you into a locust swarm.
- **Swarm stats:** hits everything within 3 m every 0.3 s, +2% more damage per Swarm's Advance (max 50), 0 Spirit. Each hit deals physical damage to you and adds Heavy Stun buildup to you.
- **Quality:** +0.5% Cooldown Recovery Rate per 1% quality, and cooldown recovery speeds up the hits.
- **Path cost:** 4 ascendancy points: Movement Speed → As the Whispers Demand → Movement Speed (hidden) → Devotion to the King.
- **Unlock (inferred):** allocate As the Whispers Demand (grants Ritual Sacrifice). Get a Queen's Ritual (Atlas: Mysterious Rites gives an 8% chance; each Traveller's Woe notable adds +20%). Kill the Queen in the Mists, then Ritual Sacrifice her corpse ("You have proven your Devotion to the King").
- **Base damage:** not in the 1.0 client files. 0.5.x had 6–9 … 171–256 base Physical, and 1.0 removed it. To measure it, read the in-game tooltip's average hit and divide by the Attack Damage %.

| Gem level | Attack damage | Self damage per hit |
|---|---|---|
| 1 | 25% | 6–9 |
| 20 | 78% | 39–59 |
| 40 | 207% | 104–157 |

## Path of Building (PoE2)
- `pob/locust_swarm_ritualist_pob.txt`: import code.
- `pob/locust_swarm_ritualist.xml`: build file. Drop it into `Documents/Path of Building (PoE2)/Builds`.

The build uses tree version 0_5, the newest one PoB ships. PoB doesn't simulate Queen's Procession, so the DPS PoB shows is for Rapid Assault only. Rare items are example targets.

## Reproduce
`tools/poe.py` reads the GGPK and its bundles directly. It needs Python with `numpy` and `pyooz` (Oodle). Table layouts come from [poe-tool-dev/dat-schema](https://github.com/poe-tool-dev/dat-schema), which it downloads on first use.

```python
import os; os.environ['POE2_GGPK'] = r'C:/path/to/Content.ggpk'
from poe import load, get, gtext
ps = load('PassiveSkills')
[r['Name'] for r in ps if r['Id'] == 'AscendancyHuntress3Notable8']
```

### Sources
- **Ascendancy and unlock:** `PassiveSkills`, `QuestFlags` 5708, `ClientStrings` `RitualSacrificeConsumeQueen`, `RitualRuneTypes` `Queen1`, `Metadata/Monsters/VaalMonsters/ViperNapuatzi/ViperNapuatziAzmeriRitual.ot`, `metadata/passiveskillgraph.psg`.
- **Skill stats:** `GrantedEffects` 9649, `GrantedEffectStatSets` 9635, `GrantedEffectStatSetsPerLevel`, `GrantedEffectsPerLevel`, `GrantedEffectQualityStats`, `queens_procession_reservation.csd`.

Not affiliated with Grinding Gear Games.
