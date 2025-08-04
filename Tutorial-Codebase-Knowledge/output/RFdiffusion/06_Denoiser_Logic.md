# Chapter 6: Denoiser Logic

Welcome back! In our previous chapter, [Chapter 5: Diffusion Process](05_diffusion_process_.md), we explored the fundamental mathematical idea behind RFdiffusion: gradually adding noise to a clean structure (forward process) and, more importantly, the goal of *reversing* that process step-by-step to go from noise back to a clean structure (reverse process). We learned that the mathematical rules for both the forward and reverse steps are defined by the properties of the noise (like Euclidean for positions and IGSO(3) for rotations).

But how does RFdiffusion *actually* perform one step of this reverse process? The [RFdiffusion Model](04_rfdiffusion_model_.md) makes a prediction, but that prediction needs to be translated into a concrete change in the protein's coordinates. This is the job of the **Denoiser Logic**.

## What's the Problem? Translating Prediction into Action

Imagine you're trying to clean up a blurry photo. An expert image processing AI might look at the blurry photo and predict what the *original, sharp* photo looked like. That prediction is helpful, but you still need a process to actually *deblur* the current image to get closer to that sharp prediction. You can't just instantly switch to the prediction, because that would be too big of a jump. You need to take a small, mathematically sound step.

In RFdiffusion, the situation is similar:
*   The current state is a protein structure with a certain amount of noise (`x_t`).
*   The [RFdiffusion Model](04_rfdiffusion_model_.md) looks at `x_t` (and the current timestep `t`) and predicts something about the underlying clean structure (often a prediction of the final, noise-free structure, `px0`).
*   The challenge is to use this prediction (`px0`) and the mathematical rules of the reverse [Diffusion Process](05_diffusion_process_.md) for timestep `t` to calculate the *exact* coordinates and orientations for the structure at the *next*, slightly less noisy timestep `t-1` (`x_t-1`).

This is precisely what the **Denoiser Logic** does. It's the set of rules and calculations that take the model's "advice" and the diffusion "physics" and translate them into the precise movement and rotation needed for each residue in the current step.

## The Core Concept: Calculating the Next State

The **Denoiser Logic** is implemented primarily within the `Denoise` class in RFdiffusion (found in `rfdiffusion/inference/utils.py`, alongside other helper functions used by the [Inference Runner/Sampler](01_inference_runner_sampler_.md)).

Its central function is to calculate `x_t-1` from `x_t`, `px0` (the model's prediction), and the diffusion parameters for time `t`.

Think of it as performing the core reverse diffusion equation step. These equations (derived from the theory of denoising diffusion models) specify how to move from `x_t` to `x_t-1` using either:
1.  A prediction of the noise itself (`epsilon_pred`), or
2.  A prediction of the original clean state (`x0_pred` or `px0`).

RFdiffusion's model often predicts information that can be used to approximate `x0_pred`. The Denoiser Logic then uses this `px0` prediction and combines it with the current noisy state `x_t` according to the specific reverse diffusion formulas for translations (Euclidean) and rotations (IGSO(3)).

Crucially, the Denoiser Logic also incorporates the influence of **[Guiding Potentials](03_guiding_potentials_.md)** at this stage, adding their calculated gradient to the translation updates.

## How the Runner Uses the Denoiser Logic

As we saw in [Chapter 1: Inference Runner/Sampler](01_inference_runner_sampler_.md), the Sampler orchestrates the main loop. Inside the `sample_step()` method, after the [RFdiffusion Model](04_rfdiffusion_model_.md) has made its prediction, the Sampler calls the Denoiser object.

```python
# rfdiffusion/inference/model_runners.py (Simplified Sampler.sample_step)

class Sampler:
    # ... methods ...

    def sample_step(self, *, t, x_t, seq_init, final_step):
        # ... preprocess inputs and call self.model() ...

        # Use Denoiser Logic to calculate the actual next step (x_t-1)
        # self.denoiser was set up in sample_init
        x_t_1, px0_for_output = self.denoiser.get_next_pose(
            xt=x_t, # Current noisy structure [L, 14, 3] or [L, 27, 3]
            px0=px0_pred.squeeze(), # Model's prediction of the final structure [L, 14, 3]
            t=t, # Current timestep (e.g., 100 down to 1)
            diffusion_mask=self.mask_str.squeeze(), # Mask from ContigMap [L], True for fixed
        )

        # ... return results ...
```

The `self.denoiser.get_next_pose(...)` call is where the Denoiser Logic is executed. It takes the current noisy structure (`xt`), the model's prediction (`px0`), the current timestep (`t`), and structural masks (like `diffusion_mask` from the [Contig Map](02_contig_map_.md)), and returns `x_t_1`, the structure for the next step.

## What Happens Inside the Denoiser Logic (`get_next_pose`)?

The main method is `Denoise.get_next_pose`. Here's a simplified walkthrough of what it does:

1.  **Receive Inputs:** Takes the current noisy coordinates (`xt`), the model's predicted coordinates (`px0`), the timestep (`t`), and the `diffusion_mask` (from the [Contig Map](02_contig_map_.md) indicating which residues are fixed/designed).
2.  **Align Prediction:** If there are fixed residues (`diffusion_mask` contains `True`), it might align the model's prediction (`px0`) to the fixed part of the current noisy structure (`xt`). This ensures that the model's prediction is considered in the correct spatial context relative to the unmoving parts. This uses a function like `align_to_xt_motif`.
3.  **Calculate Translation Update:** It calculates the displacement needed for the C-alpha atoms (`ca_deltas`) based on `xt`, `px0`, `t`, and the Euclidean diffusion math. A helper function like `get_next_ca` is used here.
4.  **Calculate Rotation Update:** It calculates the updated backbone frames/rotations (`frames_next`) based on `xt`, `px0`, `t`, and the IGSO(3) diffusion math. A helper function like `get_next_frames` (which in turn calls `reverse_sample_vectorized` from the IGSO(3) class) is used here.
5.  **Apply Potential Gradients:** It calls the [Potential Manager](03_guiding_potentials_.md) to compute the gradient of all active guiding potentials with respect to the current coordinates (`xt`) using `get_potential_gradients`. This gradient (`grad_ca`) represents the direction to move to improve potential scores.
6.  **Combine Updates:** The translation update from the diffusion math (`ca_deltas`) is adjusted by adding the potential gradient (`grad_ca`). The influence of the potential gradient is scaled based on the timestep `t` (often less influence at the very noisy start, more as the structure solidifies).
7.  **Apply Updates:** The calculated translation delta (diffusion update + potential gradient) is applied to the newly calculated frames (`frames_next`). This gives the backbone coordinates (N, Cα, C) for the next step (`t-1`).
8.  **Handle Fixed Residues:** The coordinates of residues marked as fixed by the `diffusion_mask` are kept unchanged, overwriting any changes calculated in the previous steps for these residues.
9.  **Return Next State:** The backbone coordinates for step `t-1` are prepared, and potentially other atoms (like Cβ or full sidechains) for fixed residues are copied over from the original input or the current state. This forms the `x_t_1` structure that is returned to the Sampler loop.

Here's a sequence diagram illustrating the key interactions within `get_next_pose`:

```mermaid
sequenceDiagram
    participant S as Sampler (Runner)
    participant D as Denoiser Logic (Denoise.get_next_pose)
    participant Math as Diffusion Math (inferred from classes)
    participant M as RFdiffusion Model (Prediction px0)
    participant P as Potential Manager

    S->>D: get_next_pose(xt, px0, t, diffusion_mask)
    Note over D: Calculate next step x_t-1

    alt Fixed residues exist
        D->>D: Align px0 to xt (fixed parts)
    end

    D->>Math: Calculate translation update from xt, px0, t (get_next_ca)
    Math-->>D: ca_deltas (diff. update)

    D->>Math: Calculate rotation update from xt, px0, t (get_next_frames)
    Math-->>D: frames_next (rotated backbone coords)

    D->>P: Calculate potential gradient (get_potential_gradients)
    P-->>D: grad_ca (potential gradient)

    D->>D: Combine ca_deltas and grad_ca (diffusion update + potential nudge)

    D->>D: Apply combined delta to frames_next
    Note over D: This gives the new backbone coords (N, Ca, C) for t-1

    alt Fixed residues exist
        D->>D: Replace fixed residues with original coords
    end

    D-->>S: Return x_t-1 (structure for next step) and px0 (for output)
```

## Inside the Code

Let's look at simplified snippets from `rfdiffusion/inference/utils.py` focusing on the `Denoise` class and related functions:

```python
# rfdiffusion/inference/utils.py (Simplified Denoise.__init__)

class Denoise:
    def __init__(
        self,
        T, # Total steps
        L, # Length
        diffuser, # The Diffuser object (Euclidean + IGSO3)
        # ... other diffusion params ...
        potential_manager=None, # Object managing potentials
        # ... noise schedules, scaling factors ...
    ):
        self.T = T
        self.L = L
        self.diffuser = diffuser # Stores the diffuser object
        # ... store other params ...
        self.potential_manager = potential_manager # Stores the potential manager

        # Pre-calculate beta schedules based on diffusion config
        self.schedule, self.alpha_schedule, self.alphabar_schedule = get_beta_schedule(
            self.T, self.b_0, self.b_T, self.schedule_type, inference=True
        )

        # Set up noise schedules for scaling noise over time
        self.noise_schedule_ca = get_noise_schedule(...)
        self.noise_schedule_frame = get_noise_schedule(...)

```
The `__init__` method sets up the `Denoise` object, storing references to the `Diffuser` and `PotentialManager` and pre-calculating noise schedules needed for the diffusion math steps.

Now let's simplify `get_next_pose`:

```python
# rfdiffusion/inference/utils.py (Simplified Denoise.get_next_pose)

class Denoise:
    # ... __init__ and other methods ...

    def get_next_pose(
        self,
        xt, # current noisy structure [L, 14, 3]
        px0, # model prediction [L, 14, 3]
        t, # timestep (e.g. 100 -> 99)
        diffusion_mask, # True for fixed, False for designed [L]
        fix_motif=True, # Should fixed residues be literally fixed?
        align_motif=True, # Should px0 be aligned to fixed residues?
        include_motif_sidechains=True, # Keep sidechains of fixed residues?
    ):
        # ... assertions and setup ...

        ###############################
        ### Align pX0 onto Xt motif ###
        ###############################
        if align_motif and diffusion_mask.any():
            # This aligns the model's prediction to the current fixed residues
            px0 = self.align_to_xt_motif(px0, xt, diffusion_mask)
        px0 = px0.to(xt.device)

        # If fix_motif is False, treat all residues as designed for this step
        if not fix_motif:
            diffusion_mask[:] = False

        #################################
        ### Calculate Translation Update ###
        #################################
        # Get the next set of CA coordinates (translation update)
        noise_scale_ca = self.noise_schedule_ca(t)
        _, ca_deltas = get_next_ca(
            xt, # Current structure
            px0, # Model's prediction
            t,   # Timestep
            diffusion_mask, # Mask (only apply delta to non-fixed)
            crd_scale=self.crd_scale,
            beta_schedule=self.schedule, # Euclidean schedule
            alphabar_schedule=self.alphabar_schedule, # Euclidean schedule
            noise_scale=noise_scale_ca,
        )
        # ca_deltas is the calculated displacement for C-alpha based on Euclidean diffusion

        #############################
        ### Calculate Rotation Update ###
        #############################
        # Get the next set of backbone frames (coordinates N, Ca, C rotated)
        noise_scale_frame = self.noise_schedule_frame(t)
        frames_next = get_next_frames(
            xt, # Current structure
            px0, # Model's prediction
            t,   # Timestep
            diffuser=self.diffuser, # Contains the IGSO3 diffuser
            so3_type=self.so3_type,
            diffusion_mask=diffusion_mask, # Mask (only apply update to non-fixed)
            noise_scale=noise_scale_frame,
        )
        # frames_next contains the N, Ca, C coords after applying the calculated rotation update

        ###################################
        ### Apply Potential Gradients ###
        ###################################
        # Calculate potential gradients (forces) at current coordinates
        grad_ca = self.get_potential_gradients(
            xt.clone(), diffusion_mask=diffusion_mask
        )
        # grad_ca is the calculated gradient for C-alpha from all potentials

        # Add the potential gradient to the translation update
        # Scale the potential's influence by timestep
        ca_deltas += self.potential_manager.get_guide_scale(t) * grad_ca

        #################################
        ### Combine & Apply Updates ###
        #################################
        # Add the combined translation delta to the new frames (translation + rotation)
        frames_next = torch.from_numpy(frames_next) + ca_deltas[:, None, :]  # translate

        # Create the full atom representation for the next step
        fullatom_next = torch.full_like(xt, float("nan")).unsqueeze(0)
        fullatom_next[:, :, :3] = frames_next[None] # Put the new backbone coords in

        # Include sidechains from fixed residues if needed
        if include_motif_sidechains:
             # Copy coordinates of non-diffused (fixed) residues from current xt
             fullatom_next[:, diffusion_mask, :14] = xt[None, diffusion_mask, :14]

        # Return the structure for the next step
        return fullatom_next.squeeze()[:, :14, :], px0 # Only return first 14 atoms

```

The `get_next_ca` function implements the specific mathematical formula for updating Euclidean coordinates (C-alpha positions) during the reverse diffusion step:

```python
# rfdiffusion/inference/utils.py (Simplified get_next_ca)

def get_next_ca(
    xt, # Current structure
    px0, # Model prediction
    t,   # Timestep
    diffusion_mask, # Mask
    crd_scale,
    beta_schedule, # Euclidean schedule parameters
    alphabar_schedule, # Euclidean schedule parameters
    noise_scale=1.0,
):
    # ... scaling and setup ...

    # Get the mean and variance for sampling x_t-1 from x_t and px0
    # This is derived from the reverse diffusion SDE/ODE (often called mu_tilde_t)
    mu, sigma = get_mu_xt_x0( # Helper function to calculate the mean and variance terms
        xt, px0, t, beta_schedule=beta_schedule, alphabar_schedule=alphabar_schedule
    )

    # Sample the next C-alpha coordinates from a normal distribution
    # centered at mu, with variance scaled by sigma and noise_scale
    sampled_crds = torch.normal(mu, torch.sqrt(sigma * noise_scale))

    # The delta is the calculated change from xt's C-alpha position
    delta = sampled_crds - xt[:, 1, :]

    # Apply mask - no change for fixed residues
    if not diffusion_mask is None:
        delta[diffusion_mask, ...] = 0

    # The output coordinates are xt + delta. This is often done later in get_next_pose
    # out_crds = xt + delta[:, None, :]

    return None, delta # Return delta for C-alpha
```

Similarly, `get_next_frames` calculates the rotation update, calling into the `IGSO3` class's `reverse_sample_vectorized` method, which uses the IGSO(3) diffusion math.

Finally, `get_potential_gradients` simply asks the `PotentialManager` for the gradients:

```python
# rfdiffusion/inference/utils.py (Simplified Denoise.get_potential_gradients)

class Denoise:
    # ... methods ...

    def get_potential_gradients(self, xyz, diffusion_mask):
        # If no potential manager or it's empty, return zero gradients
        if self.potential_manager == None or self.potential_manager.is_empty():
            return torch.zeros(xyz.shape[0], 3)

        # Ensure gradients can be computed for coordinates
        xyz.requires_grad = True
        if not xyz.grad is None:
            xyz.grad.zero_() # Clear previous gradients

        # Compute the total potential energy for the current structure
        current_potential = self.potential_manager.compute_all_potentials(xyz)

        # Calculate gradients of the potential with respect to the coordinates
        # This populates xyz.grad
        current_potential.backward()

        # Get the gradients specifically for the C-alpha atoms
        Ca_grads = xyz.grad[:, 1, :]

        # Apply mask - no gradient influence for fixed residues
        if not diffusion_mask == None:
            Ca_grads[diffusion_mask, :] = 0

        # ... handle potential NaN's ...

        return Ca_grads # Return the calculated gradients
```

By combining these steps, the Denoiser Logic takes the model's prediction, the underlying diffusion math parameters for the current timestep, and any guiding potentials, and precisely computes the single step needed to move the structure towards a less noisy, and potentially higher-scoring, state.

## Connecting the Concepts

Here's how the Denoiser Logic fits into the RFdiffusion ecosystem:

| Component                       | Chapter                                 | How it relates to Denoiser Logic                                                                 |
| :------------------------------ | :-------------------------------------- | :----------------------------------------------------------------------------------------------- |
| **Inference Runner/Sampler**    | [Inference Runner/Sampler](01_inference_runner_sampler_.md) | Calls the Denoiser Logic (`get_next_pose`) at each step of the main reverse diffusion loop.      |
| **Contig Map**                  | [Contig Map](02_contig_map_.md)         | Provides the `diffusion_mask` which tells the Denoiser Logic which residues are fixed (and should not be moved) and which are designed (and should be updated). |
| **Guiding Potentials**          | [Guiding Potentials](03_guiding_potentials_.md) | Their gradients, calculated by the Potential Manager, are added to the translation updates within the Denoiser Logic's calculation of the next step. |
| **RFdiffusion Model**           | [RFdiffusion Model](04_rfdiffusion_model_.md) | Provides the crucial prediction (e.g., `px0`) that the Denoiser Logic uses, along with diffusion math, to determine the next step. |
| **Diffusion Process**           | [Diffusion Process](05_diffusion_process_.md) | Provides the underlying mathematical framework and parameters (like beta schedules, IGSO(3) properties) that the Denoiser Logic's calculations (e.g., `get_next_ca`, `get_next_frames`) are based upon. |
| **Denoiser Logic**              | This Chapter                            | Implements the practical steps for reversing the diffusion process, combining model prediction, diffusion math, and potential guidance to compute the structure for the next timestep. |
| **Protein Representations**     | [Protein Representations & Kinematics](07_protein_representations___kinematics_.md) | The Denoiser Logic operates on specific protein representations (like coordinates, frames) and uses kinematics (translations and rotations) to calculate structural changes. |
| **SE(3)-Transformer Network**   | [SE(3)-Transformer Network](08_se_3__transformer_network_.md) | A key part of the [RFdiffusion Model](04_rfdiffusion_model_.md) which produces the predictions consumed by the Denoiser Logic. |

## Conclusion

The Denoiser Logic, embodied primarily in the `Denoise` class and its `get_next_pose` method, is where the rubber meets the road in the RFdiffusion generation process. It takes the "advice" from the [RFdiffusion Model](04_rfdiffusion_model_.md)'s prediction, applies the "physics" of the reverse [Diffusion Process](05_diffusion_process_.md) for the current timestep, and incorporates any "preferences" from [Guiding Potentials](03_guiding_potentials_.md) to calculate the precise coordinate and orientation updates needed to move the protein structure from one noisy state (`x_t`) to the next, less noisy state (`x_t-1`). This step is repeated hundreds or thousands of times by the [Inference Runner/Sampler](01_inference_runner_sampler_.md) until a clear protein structure emerges.

Understanding the Denoiser Logic requires a grasp of how protein structures are represented and how their movements (translations and rotations) are described. That's what we'll cover in the next chapter: **Protein Representations & Kinematics**.

[Next Chapter: Protein Representations & Kinematics](07_protein_representations___kinematics_.md)

---

**References**: [[1]](https://github.com/RosettaCommons/RFdiffusion/blob/b44206a2a79f219bb1a649ea50603a284c225050/rfdiffusion/diffusion.py), [[2]](https://github.com/RosettaCommons/RFdiffusion/blob/b44206a2a79f219bb1a649ea50603a284c225050/rfdiffusion/inference/utils.py)