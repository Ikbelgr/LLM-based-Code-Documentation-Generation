# Chapter 4: RFdiffusion Model

Welcome back! In our journey through RFdiffusion, we've seen how the **[Inference Runner/Sampler](01_inference_runner_sampler_.md)** manages the whole process, how the **[Contig Map](02_contig_map_.md)** tells it *what* protein architecture to create, and how **[Guiding Potentials](03_guiding_potentials_.md)** let you add extra preferences or "forces" to influence the design.

But all this orchestration and guidance needs a powerful engine at its core – something that actually understands what a protein looks like and how to transform a messy, noisy structure into one. This is the job of the **RFdiffusion Model**.

## What's the Problem? Making Sense of Noise

Imagine you have a highly distorted, random collection of protein building blocks (amino acids), like a tangled mess of yarn. The **[Inference Runner/Sampler](01_inference_runner_sampler_.md)** starts here. Its goal is to slowly untangle this mess and shape it into a beautiful, folded protein structure.

At each step of the process, the Runner presents the current, slightly-less-noisy-but-still-imperfect structure to a powerful "expert". This expert needs to look at the messy structure and figure out:
*   Which parts look wrong?
*   How should those parts be moved to look more like a real protein?
*   Given the current noise level (the "timestep"), what's the best way to take *one step* towards a clear structure?

This "expert" is the **RFdiffusion Model**.

## The Core Concept: The Protein Expert Network

The **RFdiffusion Model** is the central deep learning network – you can think of it as the "brain" or the "expert artist" of the RFdiffusion system. It's been trained on countless known protein structures to learn the complex rules of how amino acids fold and interact in 3D space.

Its primary role is to take the current, noisy protein representation at a specific point in the [Diffusion Process](05_diffusion_process_.md) (a specific "timestep") and predict how to make it better – how to move it closer to a valid, folded protein structure.

It does this by predicting things like:
*   Where residues *should* be relative to each other in the final, clean structure.
*   The preferred orientations between residues.
*   Information about the likely sequence.
*   How confident it is about the prediction (related to quality scores like pLDDT).

The model uses specialized network architectures designed to handle the unique challenges of protein structures, particularly their 3D nature and symmetries. A key component of this is the **[SE(3)-Transformer Network](08_se_3__transformer_network_.md)**, which we'll explore in more detail later, but it's important to know that the RFdiffusion Model relies on these advanced building blocks.

## How the Runner Uses the RFdiffusion Model

You don't directly interact with the RFdiffusion Model when you run the software. Instead, you interact with the **[Inference Runner/Sampler](01_inference_runner_sampler_.md)** via `scripts/run_inference.py`, and the Runner calls the Model internally.

Recall the main loop from [Chapter 1](01_inference_runner_sampler_.md):

```python
# scripts/run_inference.py (Simplified loop)

# ... setup ...
sampler = iu.sampler_selector(conf)
x_t, seq_t = sampler.sample_init()

# Loop over diffusion timesteps
for t in range(int(sampler.t_step_input), sampler.inf_conf.final_step - 1, -1):
    # This is where the Sampler calls the Model and Denoiser
    px0, x_t, seq_t, plddt = sampler.sample_step(
        t=t,       # Current time step
        x_t=x_t,   # Current (noisy) structure
        seq_init=seq_t, # Current sequence guess
        final_step=sampler.inf_conf.final_step
    )
    # ... save results ...
```

Inside the `sampler.sample_step()` method, the core action involves feeding the current state to the RFdiffusion Model.

```python
# rfdiffusion/inference/model_runners.py (Simplified Sampler.sample_step)

class Sampler:
    # ... methods ...

    def sample_step(self, *, t, x_t, seq_init, final_step):
        # 1. Prepare inputs for the model
        msa_masked, ..., alpha_t = self._preprocess(
            seq_init, x_t, t)

        # 2. Pass inputs through the RFdiffusion Model
        with torch.no_grad(): # Don't compute gradients during inference
            msa_prev, pair_prev, px0_pred, state_prev, alpha, logits, plddt = self.model(
                msa_masked, ..., # Model inputs (including x_t, seq_init, t)
                t=torch.tensor(t), # Current timestep
                return_infer=True, ...) # Tell model we are doing inference

        # 3. Use Denoiser Logic to calculate the actual next structure
        x_t_1, px0_for_output = self.denoiser.get_next_pose(
            xt=x_t, # Current noisy structure
            px0=px0_pred.squeeze(), # Model's prediction (e.g. of x0)
            t=t, # Current timestep
            diffusion_mask=self.mask_str.squeeze(), ...) # Mask from ContigMap

        # ... return results ...
```

As you can see, the `self.model(...)` line is where the RFdiffusion Model is invoked. It takes the preprocessed inputs (`msa_masked`, `t`, etc.) and returns its predictions (`px0_pred`, `plddt`, etc.). The [Denoiser Logic](06_denoiser_logic_.md) then uses these predictions to calculate the actual structure for the *next* timestep (`x_t_1`).

## What Happens Inside the RFdiffusion Model?

The main class for the RFdiffusion Model is `RoseTTAFoldModule` (found in `rfdiffusion/RoseTTAFoldModel.py`). While its internal workings are complex, we can break it down into key stages that happen when its `forward` method is called:

```mermaid
sequenceDiagram
    participant R as Sampler (Runner)
    participant M as RFdiffusion Model (RoseTTAFoldModule)
    participant Emb as Input Embeddings
    participant Rec as Recycling
    participant TemplEmb as Template Embedding
    participant Sim as Iterative Simulator (Main Network)
    participant Pred as Prediction Heads

    R->>M: forward(msa_latent, msa_full, seq, xyz, idx, t, ...)
    Note over M: The RFdiffusion Model receives inputs<br/>(current noisy state, sequence, timestep, etc.)

    M->>Emb: Create initial feature representations
    Emb-->>M: msa_latent_emb, msa_full_emb, pair_emb, state_emb

    M->>Rec: Add information from previous step (recycling)
    Rec-->>M: msa_recycled, pair_recycled, state_recycled

    Note over M: Combine initial and recycled features

    alt Using Templates
        M->>TemplEmb: Incorporate template information
        TemplEmb-->>M: pair_from_templ, state_from_templ
        Note over M: Combine with current pair/state features
    end

    M->>Sim: Process features through main network blocks<br/>(iterative updates to msa, pair, structure)
    Note over Sim: This contains many layers<br/>including SE(3)-Transformers

    Sim-->>M: Updated msa, pair, rotations, translations, state, sidechain angles

    M->>Pred: Use final features to make predictions
    Note over Pred: Predict distances, orientations, sequence, quality

    Pred-->>M: Predictions (px0_pred / logits, plddt, etc.)

    M-->>R: Predictions
    Note over M: The Sampler gets the model's outputs.
```

Let's look at the simplified `forward` method in `RoseTTAFoldModule`:

```python
# rfdiffusion/RoseTTAFoldModel.py (Simplified forward method)

class RoseTTAFoldModule(nn.Module):
    # ... __init__ defines layers like latent_emb, full_emb, templ_emb, recycle, simulator, c6d_pred, aa_pred, lddt_pred ...

    def forward(self, msa_latent, msa_full, seq, xyz, idx, t,
                t1d=None, t2d=None, xyz_t=None, alpha_t=None,
                msa_prev=None, pair_prev=None, state_prev=None,
                return_raw=False, return_full=False, return_infer=False,
                use_checkpoint=False, motif_mask=None, i_cycle=None, n_cycle=None):

        # 1. Get Initial Embeddings: Turn inputs into numerical features
        msa_latent, pair, state = self.latent_emb(msa_latent, seq, idx)
        msa_full = self.full_emb(msa_full, seq, idx)

        # 2. Recycling: Add info from the previous denoising step's output
        if msa_prev is not None: # Check if this is not the very first step
             msa_recycle, pair_recycle, state_recycle = self.recycle(seq, msa_prev, pair_prev, xyz, state_prev)
             msa_latent[:,0] = msa_latent[:,0] + msa_recycle.reshape(B,L,-1)
             pair = pair + pair_recycle
             state = state + state_recycle

        # 3. Template Embedding: Incorporate information from templates (if used)
        if t1d is not None: # Check if templates are provided
             # ... potentially add timestep embedding to template features ...
             pair, state = self.templ_emb(t1d, t2d, alpha_t, xyz_t, pair, state, ...)

        # 4. Iterative Simulation / Main Network Blocks: The core computation
        # This block contains the complex layers that process MSA, Pair, and Structure features
        msa, pair, R, T, alpha_s, state = self.simulator(seq, msa_latent, msa_full, pair, xyz[:,:,:3],
                                                         state, idx, ..., motif_mask=is_frozen_residue)

        # 5. Prediction Heads: Convert the final features into useful outputs
        if return_infer: # When doing inference (generation)
            # Get the final predicted structure (px0_pred)
            xyz = einsum('bnij,bnaj->bnai', R[-1], xyz[:,:,:3]-xyz[:,:,1].unsqueeze(-2)) + T[-1].unsqueeze(-2)
            # Predict pLDDT (predicted local distance difference test)
            lddt = self.lddt_pred(state)
            # Calculate scalar plddt from logits
            pred_lddt = ... # softmax and weighted sum of bins

            # Also predict sequence logits (for sequence design)
            logits_aa = self.aa_pred(msa) # These are used in Denoiser for sequence updates

            # Return outputs needed for Denoiser and saving
            return msa[:,0], pair, xyz, state, alpha_s[-1], logits_aa.permute(0,2,1), pred_lddt
        else: # During training, predict distributions for various features
            logits = self.c6d_pred(pair) # Distogram, orientograms
            logits_aa = self.aa_pred(msa) # Masked amino acid prediction
            logits_exp = self.exp_pred(msa[:,0], state) # Predicted resolved status
            xyz_traj = einsum('rbnij,bnaj->rbnai', R, xyz[:,:,:3]-xyz[:,:,1].unsqueeze(-2)) + T.unsqueeze(-2) # Full structure trajectory

            return logits, logits_aa, logits_exp, xyz_traj, alpha_s, lddt
```

Let's quickly explain the main parts referenced here:

*   **Initial Embeddings (`latent_emb`, `full_emb`):** These modules (`rfdiffusion/Embeddings.py`) take the raw input features (like amino acid types, residue indices, masks) and convert them into high-dimensional numerical vectors that the rest of the network can process. `msa_latent` (seed MSA) and `msa_full` (extra MSA) refer to different sets of sequence alignments sometimes used as input.
*   **Recycling (`recycle`):** This module (`rfdiffusion/Embeddings.py`) takes the *outputs* from the *previous* step of the iterative network (the previous "recycle" loop within the model's forward pass, distinct from the diffusion timestep loop) and adds them back into the input features for the current step. This allows the network to refine its understanding based on its own previous predictions. RFdiffusion models often use this recycling mechanism, adapted from AlphaFold.
*   **Template Embedding (`templ_emb`):** If you provide template structures, this module (`rfdiffusion/Embeddings.py`) processes their information (distances, orientations, sequences) and integrates it into the main pair and state features.
*   **Iterative Simulator / Main Network Blocks (`simulator`):** This is the heart of the model (`rfdiffusion/Track_module.py`, specifically the `IterativeSimulator` and `IterBlock` classes). It contains many layers that repeatedly process and refine the MSA, Pair, and State features. This is where the complex geometric reasoning happens. Inside these blocks are different types of attention mechanisms, including the **[SE(3)-Transformer Network](08_se_3__transformer_network_.md)** which is crucial for handling 3D coordinates and rotations correctly. It outputs updated features and predicted relative rotations (`R`) and translations (`T`) for each residue, which describe how the structure is changing.
*   **Prediction Heads (`c6d_pred`, `aa_pred`, `lddt_pred`, `exp_pred`):** These modules (`rfdiffusion/AuxiliaryPredictor.py`) take the final processed features from the main network blocks and project them to predict specific outputs:
    *   `c6d_pred`: Predicts distributions over inter-residue distances (distograms) and orientations (orientograms).
    *   `aa_pred`: Predicts the likelihood of each amino acid type at masked sequence positions.
    *   `lddt_pred`: Predicts the confidence of the local structure (pLDDT).
    *   `exp_pred`: Predicts if a residue is likely to be experimentally resolved.

For inference (protein generation), RFdiffusion primarily uses the structure prediction derived from the final `R` and `T` outputs of the `simulator` (`xyz` when `return_infer` is True) and the `plddt`. The sequence logits (`logits_aa`) are used by the Denoiser if sequence design is enabled.

## How It Connects to Other Concepts

*   **[Inference Runner/Sampler](01_inference_runner_sampler_.md):** Calls the Model's `forward` method at each timestep.
*   **[Contig Map](02_contig_map_.md):** Provides masks and mappings that inform the model which parts are fixed vs. designed. The model might use these masks internally to guide its processing. The sequence input (`seq`) is derived from the Contig Map and potentially an input PDB.
*   **[Guiding Potentials](03_guiding_potentials_.md):** Do *not* directly influence the model's output itself. Instead, the **[Denoiser Logic](06_denoiser_logic_.md)** uses the gradient of the potentials *in addition* to the model's prediction when calculating the next step's structure.
*   **[Diffusion Process](05_diffusion_process_.md):** The model is trained to predict outputs consistent with the reverse steps of the diffusion process. The input `t` (timestep) tells the model the current noise level, which influences its prediction.
*   **[Denoiser Logic](06_denoiser_logic_.md):** Takes the model's predictions (like `px0_pred` / the denoised structure prediction) and the current noisy structure (`x_t`) to calculate the actual structure for the next step (`x_t_1`), incorporating diffusion math and potential guidance.
*   **[Protein Representations & Kinematics](07_protein_representations___kinematics_.md):** The model works with specific representations of protein structure (like backbone coordinates, internal angles) and uses kinematics (rotations and translations) to predict structural changes.
*   **[SE(3)-Transformer Network](08_se_3__transformer_network_.md):** This is a specialized type of layer used extensively *within* the main network blocks (`simulator`) to process the 3D structural information effectively.

The RFdiffusion Model is the core computational engine that performs the heavy lifting of predicting protein structure modifications at each step of the denoising process, guided by its training on known protein structures.

## Conclusion

The RFdiffusion Model is the sophisticated neural network that serves as the protein structure prediction engine within RFdiffusion. Called by the [Inference Runner/Sampler](01_inference_runner_sampler_.md) at every timestep, it processes the current noisy structure, sequence, and other inputs through complex layers (including [SE(3)-Transformers](08_se_3__transformer_network_.md)) to predict how to move towards a realistic, folded protein structure. Its outputs, like predictions of denoised coordinates and quality scores, are then used by the [Denoiser Logic](06_denoiser_logic_.md) to calculate the structure for the next step in the [Diffusion Process](05_diffusion_process_.md).

Now that we've explored the "brain" of RFdiffusion, let's delve into the mathematical framework that governs the entire process of adding and removing noise: the **Diffusion Process**.

[Next Chapter: Diffusion Process](05_diffusion_process_.md)

---

 **References**: [[1]](https://github.com/RosettaCommons/RFdiffusion/blob/b44206a2a79f219bb1a649ea50603a284c225050/rfdiffusion/Attention_module.py), [[2]](https://github.com/RosettaCommons/RFdiffusion/blob/b44206a2a79f219bb1a649ea50603a284c225050/rfdiffusion/AuxiliaryPredictor.py), [[3]](https://github.com/RosettaCommons/RFdiffusion/blob/b44206a2a79f219bb1a649ea50603a284c225050/rfdiffusion/Embeddings.py), [[4]](https://github.com/RosettaCommons/RFdiffusion/blob/b44206a2a79f219bb1a649ea50603a284c225050/rfdiffusion/RoseTTAFoldModel.py), [[5]](https://github.com/RosettaCommons/RFdiffusion/blob/b44206a2a79f219bb1a649ea50603a284c225050/rfdiffusion/Track_module.py)