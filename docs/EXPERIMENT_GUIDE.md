# DigiSoup Lab Experiment Documentation

## Objective

DigiSoup is a chaotic, entropic simulation designed to explore emergent behaviors in critter populations.  
The goal is to observe spontaneous patterns in:

- Population diversity  
- Energy dynamics  
- Spatial behavior and clustering  
- Stochastic event adaptation

No behaviors are artificially enforced; emergent patterns are purely the result of interactions and environmental chaos.

---

## Metrics Collected

Each update cycle (UD) tracks:

| Metric | Description |
|--------|-------------|
| Total_Critters | Number of critters alive |
| Avg_Energy | Average energy across all critters |
| Total_Food | Food units present |
| Lone_Critters | Critters with <2 neighbors (drifters) |
| Type Counts | Number of critters per type (proto, pred-like, giver, etc.) |
| Zone Distribution | Number of critters in each environmental zone (hot, cold, fertile) |
| Random_Events | Number of events this UD (storms, random spawns, etc.) |

### Derived Observables

- **Emergent Patterns:** Clustering, predation dominance, giver/hoarder food patterns
- **Spatial Distribution:** Drifter movement and zone occupancy
- **Energy Dynamics:** Fluctuations in average energy and population rebounds
- **Event Adaptation:** Population response to stochastic events

---

## Success Criteria

1. **Population Diversity**
   - Multiple critter types coexist naturally
   - No forced dominance of any type

2. **Energy & Survival**
   - Average energy fluctuates but does not collapse
   - Population rebounds after perturbations

3. **Spatial Behavior**
   - Clustering in fertile zones occurs naturally
   - Drifters explore underpopulated zones

4. **Random Events**
   - Temporary disruption from storms or random spawns
   - System remains viable

5. **Emergent Behavior**
   - Observable patterns arise spontaneously
   - High variance across independent runs

---

## Perfect Storm Scenario

- High diversity of critter types coexisting  
- Givers cluster near abundant food, predators form roaming patterns  
- Spatially distributed drifters prevent local extinction  
- Stochastic storms trigger adaptive responses  
- Emergent behavior observable both in CSV metrics and Pygame visualizations

---

## Notes

- All metrics are recorded to CSV per UD for post-hoc analysis.  
- No external interference is introduced in the simulation to ensure entropy-driven dynamics.  
- Pygame visualization can be used to confirm emergent behaviors visually.
