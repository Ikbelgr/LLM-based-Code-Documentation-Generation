# Chapter 1: Inference Runner/Sampler

Welcome to the RFdiffusion tutorial! We're going to dive into how this powerful tool generates protein structures. Think of it like building with LEGOs, but instead of clicking blocks together, we're starting with a messy pile and gradually making it look like the protein we want.

But how does this whole process *start* and *manage* itself? That's where the **Inference Runner/Sampler** comes in.

## What's the Problem?

Imagine you want to create a brand new protein structure from scratch. This isn't like predicting the structure of a known sequence (like AlphaFold does). You're asking the system to *invent* a structure that fits certain criteria (which we'll talk about in later chapters).

This is a challenging task! You can't just magically produce the final structure. Instead, RFdiffusion uses a process inspired by physics, specifically how things spread out or "diffuse." It starts with something completely random and noisy and then, step-by-step, removes that noise until a clear, structured protein emerges.

## Enter the Inference Runner/Sampler

The **Inference Runner/Sampler** is the core piece of code that manages this entire process. You can think of it as the "project manager" or "conductor" of the protein generation task. Its main job is to orchestrate the steps needed to turn a noisy starting point into a finished protein structure.

It handles the overall flow:

1.  **Getting Started:** It sets up everything and creates the initial noisy structure.
2.  **Running the Loop:** It repeatedly feeds the current state to the core prediction model and uses the model's output to calculate the next, less noisy state.
3.  **Finishing Up:** It keeps going until the structure is clear and ready, then outputs the result.

Let's look at a common use case: Generating a new protein structure without any templates, starting purely from noise (though you can also use RFdiffusion to design proteins around existing structures, which we'll explore later). The Inference Runner/Sampler is what makes this happen.

## How Do You Use It?

You primarily interact with the Inference Runner/Sampler through the main script `scripts/run_inference.py`. This script sets up the Sampler based on your configuration and then tells it to start the generation process.

Here's a simplified look at the main loop in `run_inference.py` that uses the Sampler:

```python
# scripts/run_inference.py (Simplified)

# ... initialization code ...

# Initialize the sampler (this sets up everything)
sampler = iu.sampler_selector(conf)

# Get the initial noisy structure and sequence
x_init, seq_init = sampler.sample_init()

x_t = torch.clone(x_init)
seq_t = torch.clone(seq_init)

# Loop over the diffusion time steps (from noisy to clean)
for t in range(int(sampler.t_step_input), sampler.inf_conf.final_step - 1, -1):
    # Ask the sampler to take one step in the denoising process
    px0, x_t, seq_t, plddt = sampler.sample_step(
        t=t,       # Current time step
        x_t=x_t,   # Current (noisy) structure
        seq_init=seq_t, # Current sequence guess
        final_step=sampler.inf_conf.final_step # When to stop denoising structure
    )

    # Store results for later (trajectory, final output)
    # ... append to lists ...

# ... code to save final protein and trajectory ...
```

In this snippet:

1.  `sampler = iu.sampler_selector(conf)`: This line creates an instance of the Sampler (or one of its variations), loading all the necessary settings from your configuration.
2.  `x_init, seq_init = sampler.sample_init()`: This calls the Sampler to create the starting point – a very noisy structure (`x_init`) and an initial guess for the sequence (`seq_init`).
3.  `for t in range(...)`: This loop represents the core iterative process. It counts down from a high "noise" value (`t_step_input`) towards a low "noise" value (`final_step`).
4.  `px0, x_t, seq_t, plddt = sampler.sample_step(...)`: Inside the loop, for each time step `t`, the script asks the `sampler` to perform a `sample_step`. It gives the sampler the current noisy structure (`x_t`) and sequence (`seq_t`). The sampler does its work and returns the structure for the *next* time step (`x_t`) and other information like the model's prediction of the final structure (`px0`).
5.  The loop repeats, gradually reducing the noise in `x_t`, until it reaches `final_step`.

This structure shows how the `run_inference.py` script relies on the `Sampler` to handle the details of the diffusion process.

## What Happens Inside the Sampler?

The `Sampler` class (found in `rfdiffusion/inference/model_runners.py`) contains the logic for managing the diffusion loop.

Let's look at the two main methods used in the loop above:

### 1. `sample_init()`

This method is responsible for setting up the beginning of the diffusion process.

```python
# rfdiffusion/inference/model_runners.py (Simplified)

class Sampler:
    # ... __init__ method ...

    def sample_init(self, return_forward_trajectory=False):
        # ... loads input PDB if provided ...

        # Create the object that understands protein constraints (ContigMap)
        self.contig_map = self.construct_contig(self.target_feats)
        # ... determines lengths, masks, etc. ...

        # Create the object that manages extra constraints (PotentialManager)
        self.potential_manager = PotentialManager(...)

        # Generate the initial coordinates (usually noisy or loaded from PDB)
        # If not partial diffusion, get_init_xyz makes a noisy structure
        if self.diffuser_conf.partial_T:
             # ... load coordinates from input PDB ...
             xyz_mapped = xyz_27
        else:
             # ... initialize coordinates at the origin ...
             xyz_mapped = get_init_xyz(xyz_mapped).squeeze()

        # Generate the initial sequence (usually masked or loaded)
        seq_t = torch.full((1,L_mapped), 21).squeeze() # 21 is mask
        # ... fill in known sequence parts ...

        # Add noise to the initial coordinates if partial diffusion is used
        # Diffuse the contig-mapped coordinates
        fa_stack, xyz_true = self.diffuser.diffuse_pose(...)
        xT = fa_stack[-1].squeeze()[:,:14,:] # Get the most noisy state

        # Set up the object that calculates the next step (Denoiser)
        self.denoiser = self.construct_denoiser(...)

        # ... apply symmetry if needed ...

        return xT, seq_T # Return the initial noisy state
```

`sample_init` does several important things:

*   It processes any input PDB (`self.inf_conf.input_pdb`) you might have provided (for partial diffusion or defining a target).
*   It constructs a [Contig Map](02_contig_map_.md) object, which defines the regions of the protein being generated/kept fixed, their lengths, and their relationship to any input structures.
*   It sets up the [Potential Manager](03_guiding_potentials_.md), which applies extra constraints or "guiding potentials" during diffusion.
*   It generates the actual starting coordinates (`xT`):
    *   If you're generating a structure completely from noise (not partial diffusion), it uses `get_init_xyz` to create coordinates centered around the origin with lots of noise.
    *   If you're doing partial diffusion (starting from an existing PDB), it takes coordinates from that PDB and adds noise up to a specified level (`partial_T`).
*   It generates the initial sequence (`seq_T`), usually starting with masked tokens except for any residues fixed from an input PDB.
*   It constructs the [Denoiser Logic](06_denoiser_logic_.md) object, which is essential for calculating the next step in the diffusion process.

Finally, it returns the initial noisy structure (`xT`) and sequence (`seq_T`) to the main loop in `run_inference.py`.

### 2. `sample_step()`

This method is called repeatedly within the loop to perform one step of the reverse diffusion process, going from a noisy state `t` to a slightly less noisy state `t-1`.

Here's a simplified sequence diagram showing the main interactions within `sample_step`:

```mermaid
sequenceDiagram
    participant R as Sampler (Runner)
    participant Prep as _preprocess
    participant M as RFdiffusion Model
    participant D as Denoiser

    R->>Prep: _preprocess(current_seq, current_xyz, timestep t)
    Note over Prep: Formats inputs for the model<br/>(features, masks, etc.)
    Prep-->>R: Model inputs

    R->>M: model.forward(model inputs)
    Note over M: Predicts less noisy state<br/>(like px0)
    M-->>R: Model prediction (px0, etc.)

    R->>D: denoiser.get_next_pose(current_xyz, model_px0, timestep t, ...)
    Note over D: Calculates next step's position<br/>using Denoiser Logic
    D-->>R: Next step's position (x_t-1)

    R-->>RunScript: Next state (x_t-1, seq_t-1), px0, plddt
```

And here's a simplified code breakdown:

```python
# rfdiffusion/inference/model_runners.py (Simplified)

class Sampler:
    # ... __init__ and sample_init methods ...

    def sample_step(self, *, t, x_t, seq_init, final_step):
        # Prepare the current state (x_t, seq_init) for the model
        msa_masked, ..., alpha_t = self._preprocess(
            seq_init, x_t, t)

        # Pass the prepared inputs through the RFdiffusion Model
        # This is the core neural network prediction
        with torch.no_grad(): # Don't calculate gradients during inference
            msa_prev, pair_prev, px0_pred, state_prev, alpha, logits, plddt = self.model(
                msa_masked, ..., # Model inputs
                t=torch.tensor(t), # Current timestep
                return_infer=True, ...)

        # Use Denoiser Logic to calculate the actual next step (x_t-1)
        # px0_pred is the model's prediction *of the final* structure (x0),
        # but we need the structure at the *next timestep* (x_t-1)
        x_t_1, px0_for_output = self.denoiser.get_next_pose(
            xt=x_t, # Current noisy structure
            px0=px0_pred.squeeze(), # Model's prediction of the final structure
            t=t, # Current timestep
            diffusion_mask=self.mask_str.squeeze(), ...) # Mask indicating diffused regions

        # Update sequence and apply symmetry if configured
        seq_t_1 = torch.clone(seq_init) # Sequence usually doesn't change per step

        # Return results for the next loop iteration and saving
        return px0_for_output, x_t_1, seq_t_1, plddt
```

The `sample_step` method:

1.  Calls `_preprocess`: This internal helper function takes the current structure and sequence and formats them into the specific tensors (like `msa_masked`, `t1d`, `t2d`) that the [RFdiffusion Model](04_rfdiffusion_model_.md) expects as input.
2.  Calls `self.model()`: This is where the [RFdiffusion Model](04_rfdiffusion_model_.md) (a neural network) does its prediction. Given the current noisy structure, sequence, and timestep, it predicts a less noisy version or the change needed to move towards a clear structure.
3.  Calls `self.denoiser.get_next_pose()`: The model's direct output isn't the final structure, or even necessarily the structure for the *very next* timestep. The [Denoiser Logic](06_denoiser_logic_.md) takes the model's prediction and the current noisy structure to calculate the actual structure (`x_t_1`) for the subsequent, slightly less noisy timestep `t-1`.
4.  Returns the results: The function returns `x_t_1` (the structure for the next step, which feeds back into the loop), the model's prediction of the final structure (`px0_for_output`), the sequence (which usually stays the same throughout diffusion), and metrics like predicted lDDT (`plddt`).

This cycle repeats `t_step_input` times, gradually refining the structure from noise (`x_init` at timestep `t_step_input`) down to a clear protein (`x_t` at timestep `final_step`).

## Orchestrating Other Components

As the "project manager," the Sampler relies on several other key components of RFdiffusion. Here's how it connects to concepts we'll explore in later chapters:

| Component                       | Chapter                                 | How the Runner Uses It                                                                 |
| :------------------------------ | :-------------------------------------- | :------------------------------------------------------------------------------------- |
| **Contig Map**                  | [Contig Map](02_contig_map_.md)         | Defines the protein segments, their lengths, and how they relate to input PDBs. The Sampler uses it during `sample_init` to set up the protein definition. |
| **Guiding Potentials**          | [Guiding Potentials](03_guiding_potentials_.md) | Apply extra forces or preferences (e.g., keeping residues near a ligand). The Sampler sets up the Potential Manager in `sample_init`, and the Denoiser uses it in `sample_step`. |
| **RFdiffusion Model**           | [RFdiffusion Model](04_rfdiffusion_model_.md) | The neural network that predicts how to denoise the structure. The Sampler calls this model in each `sample_step`. |
| **Diffusion Process**           | [Diffusion Process](05_diffusion_process_.md) | The mathematical framework for adding and removing noise. The Sampler uses the Diffuser object in `sample_init` to add initial noise and the Denoiser object (which uses the diffusion math) in `sample_step`. |
| **Denoiser Logic**              | [Denoiser Logic](06_denoiser_logic_.md) | The specific rules for calculating the next step's structure based on the model's prediction and the diffusion math. The Sampler calls the Denoiser object in each `sample_step`. |
| **Protein Representations**     | [Protein Representations & Kinematics](07_protein_representations___kinematics_.md) | How protein structures (like coordinates) are represented. The Sampler works with these representations throughout `sample_init` and `sample_step`. |
| **SE(3)-Transformer Network**   | [SE(3)-Transformer Network](08_se_3__transformer_network_.md) | A key part of the RFdiffusion Model architecture. While the Sampler doesn't interact with it directly, this network is inside the Model it calls during `sample_step`. |

The Sampler ties all these pieces together to execute the overall protein generation protocol.

## Conclusion

In this chapter, we learned that the Inference Runner/Sampler (specifically implemented by the `Sampler` class and its variants like `SelfConditioning` and `ScaffoldedSampler`) is the central orchestrator of the RFdiffusion process. It sets up the initial noisy state and manages the iterative denoising loop, calling upon other critical components like the Model and the Denoiser at each step until a final protein structure is generated.

Now that you understand the overall process flow managed by the Runner, let's look at how you define *what* protein you want to generate: by specifying which parts are fixed, which are designed, and how they connect. This is the role of the **Contig Map**.

[Next Chapter: Contig Map](02_contig_map_.md)

---

**References**: [[1]](https://github.com/RosettaCommons/RFdiffusion/blob/b44206a2a79f219bb1a649ea50603a284c225050/rfdiffusion/inference/model_runners.py), [[2]](https://github.com/RosettaCommons/RFdiffusion/blob/b44206a2a79f219bb1a649ea50603a284c225050/scripts/run_inference.py)