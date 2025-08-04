# Chapter 5: Diffusion Process

Welcome back! In our previous chapters, we've explored the key players in RFdiffusion: the **[Inference Runner/Sampler](01_inference_runner_sampler_.md)** that manages the whole process, the **[Contig Map](02_contig_map_.md)** that defines the protein architecture, the **[Guiding Potentials](03_guiding_potentials_.md)** that add extra preferences, and the powerful **[RFdiffusion Model](04_rfdiffusion_model_.md)** that acts as the protein expert.

Now, let's zoom out and understand the fundamental *mathematical idea* that makes this generative process work. How does RFdiffusion go from a completely random starting point to a structured protein? This is governed by the **Diffusion Process**.

## What's the Problem? Generating Structure from Nothing

Imagine you want to create a beautiful, intricate protein structure, but you have to start with just random noise – like a screen full of static, or a box of protein building blocks all jumbled up with no order. How can you possibly find a valid, folded protein shape within that initial chaos?

Simply trying to "guess" a protein structure randomly wouldn't work; the space of possible random arrangements is infinitely huge, and almost none of them would look like a real protein.

The **Diffusion Process** provides a framework to tackle this. Instead of directly trying to guess the final structure, it defines a gradual path between a simple, noisy state and a complex, structured state.

## The Core Concept: Forward (Noising) and Reverse (Denoising)

The Diffusion Process in RFdiffusion is based on a two-part idea:

1.  **Forward Diffusion Process (Adding Noise):** This is a hypothetical process where you start with a real, clean protein structure and gradually add noise to it over many small time steps. Think of it like taking a clear photograph and slowly adding static, or taking an organized box of LEGOs and shaking it more and more until it's a completely random pile. As you add more noise, the structure loses its shape and eventually becomes pure randomness.
    *   In RFdiffusion, noise is added to both the *positions* (translations) and the *orientations* (rotations) of the protein's backbone atoms.

2.  **Reverse Diffusion Process (Removing Noise):** This is the *actual* process that RFdiffusion performs during generation. It's the opposite of the forward process. You start with a state of pure noise (like the completely static screen or the totally jumbled LEGO pile) at a "high" timestep `T`, and then, step-by-step, you apply a learned process to *remove* noise, moving towards a "low" timestep (like step 0). If you can accurately reverse the forward steps, you'll end up with a clean, structured protein.
    *   This reverse step isn't simple! Knowing how to remove noise effectively at each step requires understanding the underlying structure you're trying to recover. This is where the **[RFdiffusion Model](04_rfdiffusion_model_.md)** comes in – it learns to predict how to take these crucial reverse steps.

## How Noise is Added (Forward Process)

RFdiffusion adds noise to two main aspects of the protein backbone at each residue:

1.  **Translations (Positions):** This is standard Euclidean noise, similar to what's used in image diffusion models. At each step, a small random vector is added to the coordinates of the protein's atoms (specifically the backbone N, Cα, C atoms). Over many steps, these small random shifts accumulate, making the structure increasingly distorted and spread out.
    *   The amount of noise added at each step is controlled by a **noise schedule**, which typically increases the amount of noise added per step over time.
2.  **Rotations (Orientations):** This is more complex because protein backbones have orientations. Noise is added to the *rotations* of the local backbone frames (defined by the N, Cα, C atoms for each residue). This noise is not standard Euclidean noise but is based on a specific distribution for rotations called the **IGSO(3) distribution**. Adding IGSO(3) noise gradually randomizes the orientation of each residue's local coordinate system.

The code implementing this forward process is primarily found in `rfdiffusion/diffusion.py`. There are classes for `EuclideanDiffuser` and `IGSO3` (for SO(3) which is the group of 3D rotations).

Let's look at how the **[Inference Runner/Sampler](01_inference_runner_sampler_.md)** uses the forward process to *create* the initial noisy structure when you start a generation run (especially if you are doing partial diffusion or generating from noise).

Recall from [Chapter 1](01_inference_runner_sampler_.md), the `Sampler`'s `sample_init()` method sets things up. It creates a `Diffuser` object and then uses it to add noise.

```python
# rfdiffusion/inference/model_runners.py (Simplified Sampler.sample_init)

class Sampler:
    # ...

    def sample_init(self, return_forward_trajectory=False):
        # ... contig map, potentials setup ...

        # Create the object that knows how to add/remove noise based on math
        # This object contains both Euclidean and IGSO3 diffusers
        self.diffuser = Diffuser(...) # Parameters from config

        # Get initial coordinates (could be from input PDB or at origin)
        # ... xyz_mapped = ...

        # Add noise to the initial coordinates using the Diffuser
        # This simulates the forward diffusion process up to a high noise level (T)
        fa_stack, xyz_true = self.diffuser.diffuse_pose(
            xyz_mapped, # The starting (potentially clean) structure
            ...,
            t_list=None # We usually want the *most* noisy state, not a list of timesteps
        )
        # Get the structure at the highest noise level
        xT = fa_stack[-1].squeeze()[:,:14,:] # Select C-alpha and other important atoms

        # ... rest of initialization ...
        return xT, seq_T # Return the initial noisy state
```

Here, `self.diffuser.diffuse_pose(...)` is called. This method in the `Diffuser` class (from `rfdiffusion/diffusion.py`) orchestrates the addition of *both* translational and rotational noise over the specified number of timesteps `T`.

Inside `Diffuser.diffuse_pose`, it calls the specialized diffusers:

```python
# rfdiffusion/diffusion.py (Simplified Diffuser.diffuse_pose)

class Diffuser:
    # ... __init__ creates self.eucl_diffuser and self.so3_diffuser ...

    def diffuse_pose( self, xyz, ... ):
        # ... centering and scaling ...

        # 1. Diffuse translations (Euclidean noise)
        diffused_T, deltas = self.eucl_diffuser.diffuse_translations(
            xyz[:, :3, :].clone(), # Use backbone atoms (N, Ca, C)
            diffusion_mask=diffusion_mask # Don't diffuse fixed parts
        )

        # 2. Diffuse frames/rotations (IGSO3 noise)
        diffused_frame_crds, diffused_frames = self.so3_diffuser.diffuse_frames(
            xyz[:, :3, :].clone(), # Use backbone atoms
            diffusion_mask=diffusion_mask.numpy(),
            t_list=None
        )

        # 3. Combine diffused translations and rotations to get full coordinates
        # ... calculation using diffused_T and diffused_frames ...
        diffused_fa = ... # Stack of coordinates over time steps [T, L, 27, 3]

        return diffused_fa, xyz_true
```

*   `self.eucl_diffuser.diffuse_translations` uses the `EuclideanDiffuser` to add noise to positions. A core method here is `apply_kernel` which adds noise for a *single* step, and `apply_kernel_recursive` which applies it over *all* steps:

```python
# rfdiffusion/diffusion.py (Simplified EuclideanDiffuser)

class EuclideanDiffuser:
    # ... __init__ sets up beta_schedule ...

    def apply_kernel(self, x, t, diffusion_mask=None, var_scale=1):
        # Gets variance for this timestep 't' from the schedule
        b_t = self.beta_schedule[t_idx]
        # Mean is scaled original position, variance is b_t
        mean = torch.sqrt(1 - b_t) * ca_xyz
        var = torch.ones(L, 3) * (b_t) * var_scale

        # Samples from a normal distribution with this mean and variance
        sampled_crds = torch.normal(mean, torch.sqrt(var))
        delta = sampled_crds - ca_xyz # The actual noise added

        # Applies mask: noise delta is zero for non-diffused residues
        if not diffusion_mask is None:
            delta[diffusion_mask, ...] = 0

        out_crds = x + delta[:, None, :] # Add noise to all backbone atoms

        return out_crds, delta

    def apply_kernel_recursive(self, xyz, diffusion_mask=None, var_scale=1):
        # Loops from t=1 to T, calling apply_kernel at each step
        cur_xyz = torch.clone(xyz)
        for t in range(1, self.T + 1):
             cur_xyz, cur_T = self.apply_kernel(cur_xyz, t, ...)
             # Stores results...
        # Returns stack of structures at each timestep
        return torch.stack(bb_stack).transpose(0, 1), torch.stack(T_stack).transpose(0, 1)

    # diffuse_translations just calls apply_kernel_recursive
    def diffuse_translations(self, xyz, diffusion_mask=None, var_scale=1):
         return self.apply_kernel_recursive(xyz, diffusion_mask, var_scale)

```

*   `self.so3_diffuser.diffuse_frames` uses the `IGSO3` class to add noise to rotations. This involves more complex math related to rotations on the SO(3) manifold, including pre-calculated values for the IGSO(3) distribution.

```python
# rfdiffusion/diffusion.py (Simplified Diffuser.diffuse_pose calling IGSO3)

class IGSO3:
    # ... __init__ loads/calculates igso3_vals ...

    def sample_vec(self, ts, n_samples=1):
        # Samples random rotation vectors based on IGSO3 distribution
        # ... uses pre-calculated CDFs and random numbers ...
        return sampled_vector # [len(ts), N, 3] rotation vectors

    def diffuse_frames(self, xyz, t_list, diffusion_mask=None):
        # 1. Calculate true backbone rotation frames (R_true) from initial xyz
        # ... rigid_from_3_points ...

        # 2. Sample rotation noise vectors from IGSO3 for all timesteps
        sampled_rots = self.sample_vec(t, n_samples=num_res)

        # 3. Convert rotation vectors to rotation matrices (Perturb)
        # ... scipy_R.from_rotvec(...).as_matrix() ...

        # 4. Apply the rotation noise matrix to the true frame matrix (R_true)
        R_perturbed = np.einsum("tnij,njk->tnik", R_sampled, R_true) # Combine rotations

        # 5. Use the new perturbed frames to get perturbed coordinates
        # ... apply R_perturbed to residue coordinates ...
        perturbed_crds = ...

        return (
            perturbed_crds.transpose(1, 0, 2, 3), # [L, T, 3, 3]
            R_perturbed.transpose(1, 0, 2, 3),
        )

```

So, the `Diffuser` uses `EuclideanDiffuser` and `IGSO3` to generate a sequence of structures (`fa_stack`) starting from the initial input and adding noise step-by-step up to timestep `T`. The `sample_init` method then grabs the structure at timestep `T` (`xT`) as the starting point for the *reverse* process.

## How Noise is Removed (Reverse Process)

The goal during generation is to go from the noisy state `xT` at timestep `T` down to a clean state `x0` at timestep 0. This is the reverse of the process described above.

At each step `t` in the main loop (from `T` down to `final_step`), the **[Inference Runner/Sampler](01_inference_runner_sampler_.md)** calls `sample_step()`. This method uses the **[RFdiffusion Model](04_rfdiffusion_model_.md)** to predict information about the clean state (`px0_pred`). However, simply taking `px0_pred` isn't enough. The actual step from `x_t` to `x_t-1` needs to follow the mathematical rules of the *reverse* diffusion process.

This is handled by the **[Denoiser Logic](06_denoiser_logic_.md)**, which we'll cover in detail in the next chapter. The Denoiser takes the current noisy structure (`x_t`), the model's prediction (`px0_pred`), the current timestep (`t`), and the underlying diffusion math principles (defined by the `Diffuser` and `IGSO3` parameters) to calculate the structure for the next, less noisy timestep (`x_t-1`).

Think of the interaction like this:

```mermaid
sequenceDiagram
    participant R as Sampler (Runner)
    participant D as Denoiser Logic
    participant M as RFdiffusion Model
    participant Math as Diffusion Math (Euclidean/IGSO3)

    R->>M: Give current noisy state (x_t, t)<br/>Model predicts approx clean state (px0)
    M-->>R: px0
    R->>D: Give x_t, px0, t, Math info
    Note over D: Denoiser uses x_t, px0,<br/>t, and the reverse<br/>Diffusion Math rules<br/>to calculate the step.
    D->>Math: Query noise levels/params for t
    Math-->>D: Math parameters
    D-->>R: Calculate x_t-1 (next state)
    Note over R: Loop continues with x_t-1.
```

The "Diffusion Math" participant represents the mathematical principles encoded within the `EuclideanDiffuser` and `IGSO3` classes (specifically their reverse methods, like `reverse_sample_vectorized` in `IGSO3`, although the core calculation of the next step `x_t-1` from `x_t` and `px0` happens inside the Denoiser class itself using formulas derived from the diffusion SDEs).

The **[RFdiffusion Model](04_rfdiffusion_model_.md)** is trained to predict `px0` (or something related to the score of the noise) that is consistent with these reverse steps. The **[Denoiser Logic](06_denoiser_logic_.md)** then uses this prediction *along with* the correct diffusion math for the step `t` to `t-1` to compute `x_t-1`.

## Connecting the Concepts

Let's summarize how the Diffusion Process ties into the other RFdiffusion components:

| Component                       | Chapter                                 | How it relates to the Diffusion Process                                                                 |
| :------------------------------ | :-------------------------------------- | :------------------------------------------------------------------------------------------------------ |
| **Inference Runner/Sampler**    | [Inference Runner/Sampler](01_inference_runner_sampler_.md) | Orchestrates the main loop that iterates through the *reverse diffusion timesteps*. Creates the initial noisy state using the *forward* diffusion logic. |
| **Contig Map**                  | [Contig Map](02_contig_map_.md)         | Defines which residues are fixed (not diffused) and which are designed (fully diffused). The diffusion process is only applied to the designed parts via diffusion masks. |
| **Guiding Potentials**          | [Guiding Potentials](03_guiding_potentials_.md) | Add extra gradients that *influence* the *reverse* diffusion step calculation in the [Denoiser Logic](06_denoiser_logic_.md), nudging designed residues towards desired configurations. |
| **RFdiffusion Model**           | [RFdiffusion Model](04_rfdiffusion_model_.md) | The core neural network trained to make predictions (like `px0`) that enable the accurate calculation of the *reverse diffusion step* by the [Denoiser Logic](06_denoiser_logic_.md). |
| **Diffusion Process**           | This Chapter                            | The underlying mathematical framework (forward noising, reverse denoising) that the entire generation process is based upon. Defines how noise is added and, implicitly, how it must be removed. |
| **Denoiser Logic**              | [Denoiser Logic](06_denoiser_logic_.md) | Implements the *reverse diffusion step* calculation. It uses the model's prediction and the diffusion math (from the `Diffuser`/`IGSO3` principles) to compute the structure at the next, less noisy timestep. |
| **Protein Representations**     | [Protein Representations & Kinematics](07_protein_representations___kinematics_.md) | The specific ways protein structures are represented (coordinates, frames) are what the diffusion process is applied to. The noise addition and removal operate on these representations. |
| **SE(3)-Transformer Network**   | [SE(3)-Transformer Network](08_se_3__transformer_network_.md) | A key component *within* the [RFdiffusion Model](04_rfdiffusion_model_.md), which is trained to predict information enabling the reverse diffusion steps. |

In essence, the Diffusion Process is the "physics" of how noise is added and removed. The **[RFdiffusion Model](04_rfdiffusion_model_.md)** learns to be an "expert" at reversing this specific type of noise, and the **[Denoiser Logic](06_denoiser_logic_.md)** uses the expert's advice and the physics rules to perform each step of the reverse journey from noise to structure.

## Conclusion

The Diffusion Process is the core mathematical backbone of RFdiffusion. It describes a path from clear structures to pure noise by gradually adding specific types of noise (Euclidean for translations, IGSO(3) for rotations). The protein generation process then aims to reverse this path, starting from noise and incrementally removing it. While the `Diffuser` and `IGSO3` classes encode the rules for adding noise and aspects of the reverse process, the actual calculation of the next, less noisy structure in each step of RFdiffusion's generation loop is performed by the **[Denoiser Logic](06_denoiser_logic_.md)**, which leverages the powerful predictions of the **[RFdiffusion Model](04_rfdiffusion_model_.md)** and the principles of the reverse diffusion math.

Now that you understand the fundamental concept of the diffusion process, let's dive into how the actual reverse step, combining the model's prediction and the diffusion math, is calculated by the **Denoiser Logic**.

[Next Chapter: Denoiser Logic](06_denoiser_logic_.md)

---

**References**: [[1]](https://github.com/RosettaCommons/RFdiffusion/blob/b44206a2a79f219bb1a649ea50603a284c225050/rfdiffusion/diffusion.py), [[2]](https://github.com/RosettaCommons/RFdiffusion/blob/b44206a2a79f219bb1a649ea50603a284c225050/rfdiffusion/igso3.py)