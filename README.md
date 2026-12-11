# Warehouse Collision Avoidance: When Reaching the Goal Is Not Enough

*A physics-based engineering study of Naive, Velocity Obstacles, and ORCA across six warehouse layouts.*

**Updated December 11, 2026.** The experiments below were measured on November 17, 2026; the replacement demonstration video was recorded from the running application on December 11. Updating this article does not imply a new benchmark run.

## Watch the Project in Action

**[Watch the live project demo — actual live browser recording](warehouse-collision-avoidance/docs/demo/warehouse-live-demo.webm)**

[Download the WebM video](https://raw.githubusercontent.com/xericen/Robot/main/warehouse-collision-avoidance/docs/demo/warehouse-live-demo.webm) if your Markdown viewer does not play it inline.

[![Live comparison of Naive, VO, and ORCA](warehouse-collision-avoidance/docs/demo/parallel-demo.png)](warehouse-collision-avoidance/docs/demo/warehouse-live-demo.webm)

Here, **video link** means a clickable link to this project's recorded demonstration—not a tutorial, a paper's video, or a requirement to use YouTube. The recording is a repository-hosted WebM file (52.24 seconds, 1920 × 1800, 25 fps). The thumbnail opens the video; the download link provides the same file. If a submission platform specifically requires YouTube or another streaming host, that would be a separate hosting requirement.

The replacement recording keeps all three complete algorithm cards visible, including their maps, trajectories, simulated time, contact counts, and safety-margin events. It shows Naive, VO, and ORCA advancing in independent Newton CPU environments under the same configuration, followed by a shared pause at 16.7 seconds of simulated time. Browser viewport and video dimensions match, avoiding the earlier bottom-edge clipping. Card boundaries were checked at nine points during the moving sequence. It is a short interaction demonstration, not footage of all 90 experiments or proof that every run succeeds. The interface language in the recording is Korean; this article explains the system in English. [Recording verification](warehouse-collision-avoidance/docs/demo/verification.json).

## Problem: A Short Path Can Still Be an Unsafe Path

A warehouse robot must navigate fixed shelves while responding to workers entering its route. Global planning can produce a valid path around shelves, but that path does not determine whether the robot will maintain sufficient clearance from a moving person.

This creates three separate questions:

1. Does the robot reach its destination?
2. Does it reach the destination without contact or unsafe proximity?
3. How much computation is required to make each avoidance decision?

Treating these questions as one success score can hide important failures. A robot can touch an obstacle, continue moving, and eventually stop at its goal. A velocity decision can satisfy a geometric constraint while the physical robot takes time to attain that velocity.

The project therefore separates **route planning, local velocity selection, physical execution, and evaluation**. The objective is to compare implementation behavior under explicit conditions, not to claim a universally best or deployment-safe navigation algorithm.

## Solution: Separate Decisions from Physical Outcomes

### 1. Plan a route, then react locally

The global layer supports A*, Dijkstra, and RRT. The main avoidance benchmark fixes the global planner to A* so that changing the local controller does not also change the planning method. RRT is retained for a separate layout study; its sampling-based feasibility search should not be confused with an optimal-path guarantee. See LaValle's primary RRT materials [4].

The local layer contains three project implementations:

| Controller | Decision mechanism | Main implementation cost |
|---|---|---|
| Naive | React to current distance using slowing and repulsion | One neighbor scan: O(n) |
| VO | Predict relative-motion conflicts and evaluate candidate velocities | O(Kn), with 74 candidates by default |
| ORCA | Build velocity half-planes and solve a sequential 2D feasibility problem | O(n) constraint construction; O(n²) worst-case sequential projection |

These are costs of the current implementations, not universal timings for every implementation of those algorithms. The code does not use a spatial index. Neighbor limits, filtering, Python overhead, and early exits can change measured costs. [Implementation analysis](warehouse-collision-avoidance/docs/algorithm_analysis.md).

ORCA's original formulation describes reciprocal responsibility and low-dimensional linear programming [3]. This project uses its own implementation rather than the RVO2 library. Workers and additional AMRs follow patrol trajectories without reciprocal avoidance, so the controlled robot assumes full avoidance responsibility. The original theory must not be read as an unconditional safety guarantee for this force-controlled, nonreciprocal setup.

### 2. Execute velocities through a physics engine

Newton, built on NVIDIA Warp, supplies rigid-body simulation [5]. The measured environment uses **Newton 1.7.0, Warp 1.19.0, and CPU execution**; these are archived experiment versions, not a statement about the latest upstream release.

The controller produces a target velocity. A force controller then drives the rigid body toward it. Evaluation reads the resulting pose, velocity, contact events, and clearances.

```text
Warehouse layout + initial state + seed
                  |
                  v
           Global planner: A*
                  |
                  v
     Local controller: Naive / VO / ORCA
                  |
                  v
          Target velocity -> force control
                  |
                  v
       Newton body state and contacts
                  |
          +-------+--------+
          v                v
     2D/3D viewer     immutable run archive
                           |
                           v
                CSV -> statistics -> figures
```

The viewer observes simulation state; it does not substitute a hand-authored animation for physical measurements.

### 3. Compare matched initial conditions

Each algorithm runs in its own environment. The three comparison robots do not collide with each other. For each map/seed pair, archived initial-state hashes establish that the algorithms start from the same scene.

The representative batch is **`20261117T133155_2c92afba`**:

| Parameter | Value |
|---|---|
| Layouts | Standard, Horizontal, Zigzag, Maze, Dense, Fishbone |
| Algorithms | Naive, VO, ORCA |
| Seeds | 42–46 |
| Primary runs | 6 × 3 × 5 = 90 |
| Dynamic population | Four workers; controlled robot excluded from n |
| Encounter | Crossing; dynamic patrol |
| Global planner | A* |
| Maximum speed / safety margin | 1.2 m/s / 0.35 m |
| Time step / frame limit | 1/30 s / 5,400 frames |
| Warehouse / robot radius | 38 × 26 m / 0.42 m |

Fishbone is a project-designed, literature-inspired layout, not a reproduction of a published experimental warehouse. Layout origins and implementation boundaries are documented in [research layouts](warehouse-collision-avoidance/docs/research_layouts.md).

The archive contains 90 unique run IDs and 30 matched map/seed triplets. Earlier 60-run and 240-run studies remain available, but are not pooled into the 90-run denominator. A separate 54-run planner analysis is also outside that denominator. [Batch contract and audit](warehouse-collision-avoidance/docs/unified_batch.md).

## Evidence: Completion, Contact, and Clearance Tell Different Stories

### Define success before reading the charts

- **Goal reached:** final goal distance is at most 0.25 m and speed is at most 0.02 m/s.
- **Collision-free completion:** goal reached without the counted non-ground contact events.
- **Safe completion:** collision-free completion plus the specified static and dynamic clearance conditions.
- **Arrival time:** defined for successful arrivals; unsuccessful runs remain missing rather than being assigned the time limit.
- **Avoidance runtime:** measured around velocity selection, excluding global planning, physics, and rendering.

See [the experiment contract](warehouse-collision-avoidance/docs/unified_batch.md) and [the preserved run measurements](warehouse-collision-avoidance/results/newton/studies/20261117T133155_2c92afba/measurements.csv) for definitions and source rows.

### Results from the preserved 90-run batch

| Algorithm | Goal reached | Collision-free completion | Safe completion | Mean avoidance time, ms/step |
|---|---:|---:|---:|---:|
| Naive | 23/30 (76.7%) | 16/30 (53.3%) | 7/30 (23.3%) | 0.02626 |
| VO | 27/30 (90.0%) | 23/30 (76.7%) | 13/30 (43.3%) | 1.53575 |
| ORCA | 26/30 (86.7%) | 21/30 (70.0%) | 1/30 (3.3%) | 0.07886 |
| Total | 76/90 | 60/90 | 21/90 | — |

**Source:** [algorithm statistics](warehouse-collision-avoidance/results/newton/research/20261117T133155_2c92afba/algorithm_comparison.csv), derived from the same 90 source measurements. These are observed counts and measured means, not theoretical predictions.

![Safety-related completion metrics](warehouse-collision-avoidance/results/newton/research/20261117T133155_2c92afba/figs/01_safe_success.png)

*Figure 1. Completion metrics from the archived batch. Comparing arrival alone would hide the large gap between reaching the goal and maintaining the specified safety conditions.* [Data and methodology](warehouse-collision-avoidance/docs/unified_batch.md).

![Safe completion by map and algorithm](warehouse-collision-avoidance/results/newton/research/20261117T133155_2c92afba/figs/12_map_safe_success.png)

*Figure 2. Map-level safety results, with five seeds per map/controller. Layout sensitivity matters: aggregate counts should not be interpreted as uniform behavior across warehouses.* [Map statistics](warehouse-collision-avoidance/results/newton/research/20261117T133155_2c92afba/map_comparison.csv).

![Avoidance runtime by map](warehouse-collision-avoidance/results/newton/research/20261117T133155_2c92afba/figs/13_map_runtime.png)

*Figure 3. Runtime measured at the avoidance function, not end-to-end application latency. CPU scheduling and implementation details affect this measurement.* [Algorithm statistics](warehouse-collision-avoidance/results/newton/research/20261117T133155_2c92afba/algorithm_comparison.csv).

### Logical deductions—and where they stop

**Observation:** VO has the largest safe-completion count, 13/30, and the highest mean avoidance cost in this batch.

**Deduction:** evaluating candidate velocities bought a better observed safety outcome at a substantial computation cost under these conditions. This is a local engineering trade-off, not proof of VO's general superiority.

**Observation:** ORCA reaches the goal in 26 runs, but only one meets the strict safe-completion definition.

**Deduction:** goal-reaching is an inadequate proxy for clearance compliance in this implementation. This does not identify a unique cause or refute the original reciprocal formulation.

**Observation:** the table has 30 rows per algorithm, but only five distinct seed groups across the six maps.

**Deduction:** treating the rows as 30 independent seeds would exaggerate replication. The analysis uses seed-cluster bootstrap intervals and matched comparisons. Arrival-time comparisons also condition on successful runs, which introduces selection limitations. [Paired analysis](warehouse-collision-avoidance/results/newton/research/20261117T133155_2c92afba/paired_comparisons.csv).

The ORCA investigation checks recorded constraints and actual velocities against an independent feasibility test. It provides evidence about individual violation frames, but those frames are correlated observations. It does not establish that one controller or noncooperative workers alone caused every violation. [Research report](warehouse-collision-avoidance/results/newton/research/20261117T133155_2c92afba/research_report.md).

## Trade-offs: What the Design Gains and Gives Up

| Decision | Benefit | Cost or limitation |
|---|---|---|
| CPU physics with force control | Evaluate actual motion and contact rather than ideal velocity commands | More runtime and controller-tracking effects |
| Three isolated environments | Matched initial conditions without comparison robots interfering | Three simultaneous workers and viewers consume resources |
| Fixed verified research batch | Comparison, result, and research panels share the same source IDs | New CLI batches do not automatically replace the web's fixed dataset |
| Detailed run archives | Reconstruct settings, trajectories, source hashes, and analysis inputs | Hundreds of megabytes of historical evidence |
| 2D default, optional 3D | Lower display cost with inspectable rigid-body rendering | 3D startup and network latency remain visible |
| Renderer readiness and progress acknowledgments | Prevent physics from running far ahead of displayed frames | Slow clients can slow wall-clock progress |
| Strict safety metrics | Expose failures that arrival rates hide | Results depend on an explicitly chosen margin and event definition |

The display path uses bounded queues, binary batches, and rendering progress checks. The three 3D scenes must be ready before simultaneous movement begins. This favors observable intermediate states over maximum throughput. It does not promise every physics frame is displayed. [Presentation synchronization](warehouse-collision-avoidance/docs/viewer_presentation_sync.md), [delivery performance](warehouse-collision-avoidance/docs/live_performance.md).

## Implementation and Tooling

Python 3.12 implements simulation, experiment runners, and analysis. TypeScript handles dashboard control. Viser/WebGL renders the warehouse; NumPy, Pandas, SciPy, and Matplotlib support computation and figures. pytest, Node.js, Playwright, and Chromium cover physics, data contracts, UI methods, and actual browser behavior.

The earlier Pygame implementation is retained as a separate preliminary experiment. Its results should not be combined with Newton measurements as if they came from the same engine.

### Additional technologies actually used in the code

| Technology or technique | Where it is used | Why it matters |
|---|---|---|
| Trimesh | `warehouse_visuals.py` | Builds robot, worker, and rack render meshes procedurally; visual meshes remain separate from Newton colliders |
| WebSockets | `viewer_transport.py` | Connects the local transport bridge to Viser's message stream |
| HTTP bridge and binary framing | `viewer_transport.py`, `viewer_transport.js` | Carries ordered viewer messages through bounded queues and binary batches |
| Python subprocesses and file-based IPC | `newton_live.py` and the session API | Isolates the Newton runtime and exchanges configuration, commands, and status |
| Threading and queues | `viewer_transport.py` | Receives messages while enforcing bounded buffering |
| SHA-256 and atomic file replacement | Experiment archives and batch verification | Detects changed inputs and avoids exposing partially written result files |
| Seed-cluster bootstrap and paired analysis | `research_statistics.py` | Respects repeated measurements across maps rather than counting each row as an independent seed |
| Playwright video capture and FFmpeg | Documentation recording workflow | Records the actual browser interaction and checks that the resulting VP9/WebM stream decodes |

Trimesh and WebSockets are imported directly by the application and are available in the tested environment through its installed dependency stack. The dependency files remain the installation entry points. The documentation recording tools are separate from the simulation runtime; they are not needed to run a headless experiment.

The implementation also uses NumPy vector operations, SciPy layout connectivity analysis, Pandas CSV aggregation, Matplotlib figures with Noto Sans KR, and explicit run IDs. These details describe what the source actually uses; they do not imply a complete independent web deployment or production safety certification.

Key modules:

| Path | Responsibility |
|---|---|
| `newton_warehouse.py` | Physics loop and local-controller integration |
| `algorithms/` | Planning and avoidance implementations |
| `newton_live.py` | Interactive sessions and recorded-state control |
| `presentation_sync.py`, `viewer_transport.*` | Display readiness, bounded progress, and transport |
| `unified_batch.py` | Matched 90-condition experiment |
| `unified_analysis.py`, `verify_unified.py` | Derived outputs and integrity gates |
| `results/newton/runs/` | Per-run configuration, state, metrics, and provenance |
| `results/newton/research/` | Batch-specific reports, tables, and figures |

## Reproduce the Workflow

### Install and run a CPU smoke test

The following commands assume Bash and Python 3.12:

```bash
git clone https://github.com/xericen/Robot.git
cd Robot/warehouse-collision-avoidance
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-newton.txt

python newton_warehouse.py \
  --algorithm orca --scenario medium --agents 4 \
  --map map1 --planner astar --seed 42 \
  --frames 5400 --viewer null
```

This is a basic CLI run. It should not be assumed to reproduce every Crossing/workers contract setting. For the exact study, use the batch runner below. A 30-frame smoke test can legitimately time out because it covers only one second of simulated time.

### Open a standalone 3D viewer

```bash
python newton_warehouse.py \
  --algorithm orca --scenario medium --agents 4 \
  --map map1 --planner astar --frames 5400 \
  --viewer viser --port 8080
```

Open the Viser URL printed by the process, typically `http://localhost:8080`. Remote servers need appropriate port access or forwarding. The complete web dashboard requires its connected simulation service; this repository is not a one-command deployment of that entire service.

### Generate a new matched batch

```bash
python unified_batch.py

# Replace this value with the newly generated batch ID.
BATCH_ID='YOUR_NEW_BATCH_ID'

python unified_batch.py --resume "$BATCH_ID"
python unified_analysis.py "$BATCH_ID"
python verify_unified.py "$BATCH_ID"
```

Resume skips completed conditions and rejects incompatible source versions. Analysis does not overwrite an existing analysis directory. Verification updates the CLI active-batch pointer; the current web interface remains pinned to its verified batch until explicitly changed in code.

The existing archived study can be inspected without running it again. [Configuration](warehouse-collision-avoidance/results/newton/studies/20261117T133155_2c92afba/configuration.json), [verification](warehouse-collision-avoidance/results/newton/research/20261117T133155_2c92afba/verification.json), and [input hashes](warehouse-collision-avoidance/results/newton/research/20261117T133155_2c92afba/audit.json) establish its provenance.

### Test and inspect artifacts

```bash
python -m pytest
node tests/test_unified_ui.cjs
node tests/test_live_delivery_ui.cjs
```

The full suite includes actual CPU simulation. Browser checks additionally need Playwright, Chromium, and a running connected service.

The video is a new live interaction check; it is not a rerun of the historical experiment. The recorded batch and its denominators remain unchanged. Per-run archives preserve source hashes and dependencies so future runs can be distinguished from the published measurements.

A historical ORCA analysis CSV exceeds the single-file upload limit and is stored losslessly as gzip:

```bash
gzip -dk results/newton/research/20261117T115115_2ef7f604/orca_failure_analysis.csv.gz
```

SSH keys, environment secrets, and local live-session directories are excluded. Access-bearing session identifiers in validation artifacts are masked; scientific run IDs and data hashes remain intact.

## Limitations and Next Steps

The representative study fixes n=4 and Crossing encounters, with five seed clusters. It cannot establish scaling behavior, performance in every encounter, or superiority for cooperative robot fleets. Shared-server timing is not a controlled hardware benchmark.

Next steps are controlled increases in population and encounter difficulty, broader seed coverage, neighbor-search indexing, reciprocal behavior for surrounding agents, and separately evaluated online replanning. Each change should produce a new batch rather than silently revising the old evidence.

The central lesson is methodological: **a navigation system should be judged by physical safety outcomes and reproducible conditions, not by a plausible animation or an arrival counter alone.**

## References and Evidence

1. **Primary project data:** [90-run measurements](warehouse-collision-avoidance/results/newton/studies/20261117T133155_2c92afba/measurements.csv), batch `20261117T133155_2c92afba`, measured November 17, 2026.
2. **Project analysis:** [research report](warehouse-collision-avoidance/results/newton/research/20261117T133155_2c92afba/research_report.md), [statistical tables](warehouse-collision-avoidance/results/newton/research/20261117T133155_2c92afba/algorithm_comparison.csv), [batch methodology](warehouse-collision-avoidance/docs/unified_batch.md). These are project evidence, not peer-reviewed validation.
3. **van den Berg, Guy, Lin, and Manocha (2011).** *Reciprocal n-body collision avoidance.* Robotics Research, Springer Tracts in Advanced Robotics 70, pp. 3–19. [Authors' ORCA page and paper](https://gamma-web.iacs.umd.edu/ORCA/). Used for theoretical context; implementation differences are stated above.
4. **LaValle (1998).** *Rapidly-exploring random trees: A new tool for path planning.* Technical Report 98-11. [Author's RRT publications and explanation](https://lavalle.pl/rrtpubs.html).
5. **Newton developers.** [Official Newton source repository](https://github.com/newton-physics/newton). Engine architecture reference; experiment dependencies remain pinned in [requirements-newton.txt](warehouse-collision-avoidance/requirements-newton.txt).
6. **Project engineering notes:** [algorithm analysis](warehouse-collision-avoidance/docs/algorithm_analysis.md), [layout provenance](warehouse-collision-avoidance/docs/research_layouts.md), [simultaneous comparison](warehouse-collision-avoidance/docs/simultaneous_comparison.md), [display synchronization](warehouse-collision-avoidance/docs/viewer_presentation_sync.md).
7. **Supplementary team briefing:** [Korean PDF](warehouse-collision-avoidance/docs/team-project-summary-ko.pdf) and [editable HTML](warehouse-collision-avoidance/docs/team-project-summary-ko.html). Historical supplementary material; this English article is the current entry point.
