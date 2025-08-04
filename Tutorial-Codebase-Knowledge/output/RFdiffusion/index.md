# Tutorial: RFdiffusion

RFdiffusion is a deep learning framework designed for **generating novel protein structures**. It uses a *diffusion process* to gradually remove noise from an initial random state, guided by a sophisticated neural network model. The network, which includes specialized *SE(3)-Transformer* layers, learns the principles of valid protein structures and how to transition towards them. Users can define specific design challenges and constraints using a *contig map*, and optional *guiding potentials* can steer the process towards desired properties.


## Visual Overview

```mermaid
flowchart TD
    A0["RFdiffusion Model
"]
    A1["Diffusion Process
"]
    A2["Denoiser Logic
"]
    A3["Inference Runner/Sampler
"]
    A4["Contig Map
"]
    A5["Guiding Potentials
"]
    A6["Protein Representations & Kinematics
"]
    A7["SE(3)-Transformer Network
"]
    A3 -- "Runs inference with" --> A0
    A3 -- "Applies step from" --> A2
    A3 -- "Uses problem definition from" --> A4
    A0 -- "Uses layers from" --> A7
    A2 -- "Implements reversal using" --> A1
    A2 -- "Incorporates guidance from" --> A5
    A1 -- "Operates on" --> A6
    A6 -- "Provides structure data for" --> A7
```

## Chapters

1. [Inference Runner/Sampler
](01_inference_runner_sampler_.md)
2. [Contig Map
](02_contig_map_.md)
3. [Guiding Potentials
](03_guiding_potentials_.md)
4. [RFdiffusion Model
](04_rfdiffusion_model_.md)
5. [Diffusion Process
](05_diffusion_process_.md)
6. [Denoiser Logic
](06_denoiser_logic_.md)
7. [Protein Representations & Kinematics
](07_protein_representations___kinematics_.md)
8. [SE(3)-Transformer Network
](08_se_3__transformer_network_.md)

---