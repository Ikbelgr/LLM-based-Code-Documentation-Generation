# Chapter 3: Guiding Potentials

Welcome back! In [Chapter 1](01_inference_runner_sampler_.md), we learned about the **Inference Runner/Sampler**, the orchestrator of the RFdiffusion process. In [Chapter 2](02_contig_map_.md), we saw how the **Contig Map** provides the blueprint, defining the protein segments and their connections.

But what if you want to add more specific instructions? The Contig Map defines the *architecture* (e.g., keep this part, design a loop of this length). But maybe you want the *designed* part to be compact, or to stay close to a specific molecule, or to form contacts with another chain. The Contig Map doesn't cover these kinds of preferences.

This is where **Guiding Potentials** come in.

## What's the Problem? Adding Specific Preferences

Imagine you're using RFdiffusion to design a protein that binds to another molecule (a ligand or another protein). The [Contig Map](02_contig_map_.md) can tell RFdiffusion to design a new chain of a certain length next to your target molecule. But how do you encourage that new chain to:

1.  Fold into a compact shape?
2.  Actually get close to and make favorable interactions with the target?

Without extra guidance, the diffusion process might generate a floppy chain that drifts away. You need a way to *guide* the diffusion towards structures that meet these specific criteria.

Guiding potentials provide this mechanism. They are like extra "forces" or "preferences" that influence the direction of the diffusion process, in addition to the primary guidance provided by the RFdiffusion model itself.

## The Core Concept: Scoring and Guiding

Think of guiding potentials as mathematical functions that look at the current protein structure and calculate a single number, a "score," based on a desired property.

*   **A High Score** means the structure currently satisfies the property well (e.g., it's compact, it has good contacts).
*   **A Low Score** means the structure does not satisfy the property well.

During the [Diffusion Process](05_diffusion_process_.md), specifically in each [Denoiser Logic](06_denoiser_logic_.md) step, RFdiffusion doesn't just look at the score itself. It calculates the *gradient* of the potential with respect to the protein's coordinates.

**What's a gradient?** In simple terms, the gradient tells you which direction in the coordinate space will *increase* the score the most. It points "uphill" on the landscape defined by the potential function.

RFdiffusion then uses this gradient to add a small nudge to the protein structure. In each step, the designed parts of the structure are pushed slightly in the direction that improves the score of the guiding potentials.

This is a key difference from the fixed parts defined by the [Contig Map](02_contig_map_.md):
*   **Fixed parts:** Coordinates are *locked*. They do not move or change.
*   **Designed parts with potentials:** Coordinates are *flexible* and *influenced* by the potential's gradient, gently pushed towards states that maximize the potential's score.

It's a "guiding" force, not a hard constraint. The diffusion process balances the model's prediction (trying to denoise into a realistic protein structure) with the guidance from the potentials (trying to satisfy the desired properties).

## How to Use Guiding Potentials

You specify which guiding potentials you want to use and their settings via the command line when running `scripts/run_inference.py`, typically using the `--potentials` flag.

The value provided to `--potentials` is a comma-separated string listing each potential and its parameters. Each potential is defined by its `type` and any specific `setting:value` pairs it needs.

The format is generally:
`--potentials "potential1_type:settingA:valueA,potential2_type:settingB:valueB:settingC:valueC"`

Let's look at some common potential types implemented in RFdiffusion (you can find them in `rfdiffusion/potentials/potentials.py`):

*   `monomer_ROG`: Encourages a single chain to be compact (minimize Radius of Gyration). Useful for designing compact loops or new proteins.
    *   Example: `monomer_ROG:weight:1`
    *   Parameter: `weight` controls how strongly this potential influences the diffusion. Higher weight means stronger influence.
*   `binder_ROG`: Similar to `monomer_ROG` but specifically applies to the designed "binder" part in a binder design scenario. Assumes the binder residues are the first residues in the generated structure.
    *   Example: `binder_ROG:weight:1`
    *   Requires knowing the binder length, which RFdiffusion determines from your [Contig Map](02_contig_map_.md).
*   `interface_ncontacts`: Encourages contacts between the designed binder and the fixed target. Uses a differentiable function that gives a higher score for residues closer together.
    *   Example: `interface_ncontacts:weight:1`
    *   Requires knowing the binder length to distinguish binder and target residues.
*   `olig_contacts`: Used for symmetric oligomers to encourage/discourage contacts between specific chains based on a contact matrix. More advanced.

## Use Case Example: Designing a Binder (Revisited)

Let's revisit our binder design example. We have a target protein (Chain A, residues 1-100) and want to design a 50-residue binder (Chain B) next to it.

Using the [Contig Map](02_contig_map_.md) from Chapter 2:
*   Target: `A1-100/0` (Keep Chain A 1-100 as a receptor, not designed around)
*   Binder: `/50` (Design a new 50-residue segment)
*   Combined contig string: `A1-100/0:50` (Often written as `A1-100/0:50` or `--contigs A1-100/0 --contigs 50`, the colon notation is sometimes used for chains from different PDBs, but the slash format is more standard for segments within one PDB or newly designed - let's stick to `/` for clarity in this simple example: `A1-100/0 / 50`. *Correction*: The typical RFdiffusion syntax for binder design is `--contigs A1-100/0 --contigs 50` or `A1-100/0:50` if reading from a single input PDB where A1-100 is the receptor and the 50 is a new chain. Let's use the `: ` convention as it's common in tutorials: `--contigs A1-100/0:50`)

Now, let's add potentials to guide the binder design. We want the 50-residue binder to be compact and make contacts with Chain A.

We would add the `--potentials` flag:
`--potentials "binder_ROG:weight:1,interface_ncontacts:weight:1.5"`

*   `binder_ROG:weight:1`: Applies the Radius of Gyration potential specifically to the 50-residue *binder* region. `weight:1` gives it a standard influence.
*   `interface_ncontacts:weight:1.5`: Applies the interface contact potential between the *binder* region and the *target* region (Chain A). `weight:1.5` makes this slightly more influential than the ROG potential, prioritizing interface contacts.

So, the full command might look like:
`python scripts/run_inference.py ... --contigs A1-100/0:50 --potentials "binder_ROG:weight:1,interface_ncontacts:weight:1.5"`

This tells RFdiffusion: "Design a 50-residue chain next to Chain A residues 1-100, keep A1-100 fixed as a receptor, and in the process, gently push the designed chain to be compact and form contacts with the receptor."

## How the Runner Uses Guiding Potentials (Internal Flow)

Remember from [Chapter 1](01_inference_runner_sampler_.md), the `Sampler` object orchestrates the process. One of the things it does in its `sample_init()` method is set up the `PotentialManager`:

```python
# rfdiffusion/inference/model_runners.py (Simplified Sampler.sample_init)

class Sampler:
    # ...

    def sample_init(self, return_forward_trajectory=False):
        # ... contig map setup ...

        # Create the object that manages extra constraints (PotentialManager)
        # This reads your --potentials string and sets up the individual potential objects
        self.potential_manager = PotentialManager(...)

        # ... rest of initialization ...
        return xT, seq_T
```

The `PotentialManager` (`rfdiffusion/potentials/manager.py`) is the central class for potentials. Its `__init__` method parses the `--potentials` string and creates instances of the specific `Potential` classes you requested (like `binder_ROG` and `interface_ncontacts`).

Now, where are these potentials *applied*? They are applied within the `sample_step()` method of the `Sampler`, specifically as part of the [Denoiser Logic](06_denoiser_logic_.md).

Here's a simplified look at the interactions:

```mermaid
sequenceDiagram
    participant R as Sampler (Runner)
    participant D as Denoiser Logic
    participant PM as Potential Manager
    participant P as Individual Potentials

    R->>D: denoiser.get_next_pose(current_xyz, model_px0, timestep t, ...)
    Note over D: Denoiser needs to calculate next step.
    D->>PM: potential_manager.compute_all_potentials(current_xyz)
    Note over PM: Calculate total potential score for<br/>the current structure (current_xyz)
    PM->>P: potential1.compute(current_xyz)
    PM->>P: potential2.compute(current_xyz)<br/>...
    P-->>PM: Score1
    P-->>PM: Score2<br/>...
    PM-->>D: Total Potential Score
    Note over D: Denoiser uses Total Potential Score<br/>(and its gradient) along with<br/>Model's prediction (model_px0)<br/>to calculate next step's xyz.
    D-->>R: Next step's position (x_t-1)
```

The `PotentialManager.compute_all_potentials` method simply iterates through all the `Potential` objects it holds and calls their individual `compute(xyz)` methods, summing up the scores.

```python
# rfdiffusion/potentials/manager.py (Simplified)

class PotentialManager:
    # ... __init__ (sets up potentials_to_apply list) ...

    def compute_all_potentials(self, xyz):
        '''
            Compute the sum of all the potentials.
            xyz is the current structure coordinates [L, 27, 3]
        '''

        # Call compute() on each potential object
        potential_list = [potential.compute(xyz) for potential in self.potentials_to_apply]

        # Stack the individual potential scores
        potential_stack = torch.stack(potential_list, dim=0)

        # Return the sum of all potential scores
        return torch.sum(potential_stack, dim=0) # Returns a single scalar tensor
```

Each individual potential class (like `interface_ncontacts`) has its own `compute` method:

```python
# rfdiffusion/potentials/potentials.py (Simplified interface_ncontacts)

class interface_ncontacts(Potential):
    # ... __init__ (stores binderlen, weight, r_0, d_0) ...

    def compute(self, xyz):
        # xyz is the current structure coordinates [L, 27, 3]

        # Extract coordinates for binder and target (e.g., just Ca atoms at index 1)
        Ca_b = xyz[:self.binderlen, 1] # Binder Ca coords
        Ca_t = xyz[self.binderlen:, 1] # Target Ca coords

        # Calculate pairwise distances between binder and target Ca atoms
        dgram = torch.cdist(Ca_b[None,...].contiguous(), Ca_t[None,...].contiguous(), p=2)[0] # [Lb, Lt] distances

        # Apply a differentiable function that scores distances (closer = higher score)
        # (The formula involves r_0 and d_0 parameters)
        score = (1 - torch.pow((dgram - self.d_0) / self.r_0, 6)) / (1 - torch.pow((dgram - self.d_0) / self.r_0, 12)).float()

        # Sum up scores for all residue pairs and apply the weight
        total_interface_score = score.sum() * self.weight

        return total_interface_score # Returns a single scalar tensor
```

The `compute` method takes the current noisy structure (`xyz`) and returns a single number (`total_interface_score` in this case). This number represents how well the current structure satisfies this specific potential.

The [Denoiser Logic](06_denoiser_logic_.md) then uses the total score from `compute_all_potentials` to calculate the gradient and incorporate it into the calculation of the next, less noisy structural state (`x_t_1`). It also scales the potential's influence based on the current diffusion timestep (`t`) using the `get_guide_scale` method, often applying less guidance at the noisy beginning and more as the structure becomes clearer.

## Conclusion

Guiding Potentials are powerful tools that allow you to steer the RFdiffusion process towards structures possessing specific properties like compactness or favorable contacts, supplementing the model's general ability to generate realistic proteins. By defining these potentials via the `--potentials` flag, you provide the `PotentialManager` with the functions needed to score the current structure. This score's gradient is then used by the [Denoiser Logic](06_denoiser_logic_.md) in each diffusion step to gently guide the designed parts of the protein towards higher-scoring configurations.

You now understand how the overall process is run ([Inference Runner/Sampler](01_inference_runner_sampler_.md)), how you define the protein's architecture ([Contig Map](02_contig_map_.md)), and how you add specific structural preferences (Guiding Potentials). Next, let's look at the core prediction engine itself: the **RFdiffusion Model**.

[Next Chapter: RFdiffusion Model](04_rfdiffusion_model_.md)

---

**References**: [[1]](https://github.com/RosettaCommons/RFdiffusion/blob/b44206a2a79f219bb1a649ea50603a284c225050/rfdiffusion/potentials/manager.py), [[2]](https://github.com/RosettaCommons/RFdiffusion/blob/b44206a2a79f219bb1a649ea50603a284c225050/rfdiffusion/potentials/potentials.py)