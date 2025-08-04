# Chapter 7: Protein Representations & Kinematics

Welcome back! In our previous chapter, [Chapter 6: Denoiser Logic](06_denoiser_logic_.md), we saw how the Denoiser Logic takes the [RFdiffusion Model](04_rfdiffusion_model_.md)'s prediction and the [Diffusion Process](05_diffusion_process_.md) math to calculate the *next* structural state. But how exactly does the Denoiser (or the Model, or the Diffuser) actually *represent* the protein structure it's working on, and how does it *perform* these calculations and movements?

This is where **Protein Representations & Kinematics** come in.

## What's the Problem? Talking to a Computer About Proteins

Proteins are complex 3D molecules made of amino acids connected in a chain, folded into intricate shapes. To perform computational tasks like generating new protein structures, we need a way to:

1.  **Describe the protein:** How do we numerically represent the chain of amino acids, where each atom is in 3D space, and how they are connected?
2.  **Manipulate the protein:** How do we calculate distances between atoms, measure angles, or move parts of the protein (like shifting it or rotating it)?

You can't just show a computer a picture of a protein. You need a precise, mathematical way to define it and describe how it moves. This is like giving an architect a blueprint with exact measurements or giving a robot arm instructions using coordinates and rotation angles.

**Protein Representations** deal with *how* we describe the structure numerically. **Kinematics** deals with the *mathematical tools* to analyze and manipulate these numerical descriptions.

## The Core Concepts

RFdiffusion, like many protein structure prediction and design tools, uses standard ways to represent proteins and the mathematical field of kinematics to work with them.

### 1. Protein Representation: Numerical Descriptions

Proteins are represented as a list of amino acids, and each amino acid is represented as a collection of atoms with 3D coordinates.

*   **Amino Acids:** These are the building blocks. In RFdiffusion, like in many bioinformatics tools, amino acids are often referred to by index (0 for Alanine, 1 for Arginine, etc.) based on an internal list (`chemical.py` maps these).
    ```python
    # rfdiffusion/chemical.py (Simplified)
    num2aa=[ # List of amino acid names
        'ALA','ARG','ASN','ASP','CYS',
        # ... etc. for all 20 standard amino acids + UNK, MAS
        ]
    aa2num= {x:i for i,x in enumerate(num2aa)} # Mapping name to number
    # ... mappings to 1-letter codes etc. ...
    ```
    This allows the software to work with numbers (integers) instead of text names.
*   **Atoms:** Each amino acid has a set of atoms. The most important are the **backbone** atoms: Nitrogen (N), Alpha Carbon (Cα), and Carbonyl Carbon (C). These atoms form the continuous chain of the protein. The remaining atoms form the **sidechain**, which varies for each amino acid type.
    ```python
    # rfdiffusion/chemical.py (Simplified)
    # List of atom names for each amino acid (up to 27 atoms)
    aa2long=[
        (" N  "," CA "," C  "," O  "," CB ",  None,  None,  None,  None,  None,  None,  None,  None,  None,  None,  None,  None,  None,  None,  None,  None,  None,  None,  None,  None,  None,  None), # ala
        (" N  "," CA "," C  "," O  "," CB "," CG "," CD "," NE "," CZ "," NH1"," NH2",  None,  None,  None,  None,  None,  None,  None,  None,  None,  None,  None,  None,  None,  None,  None,  None), # arg
        # ... etc for all amino acids ...
    ]
    # N_HEAVY = 14 (Number of "heavy" atoms commonly used, N, CA, C, O, CB and up to 9 more sidechain heavy atoms)
    # N_BACKBONE_ATOMS = 3 (N, CA, C)
    ```
    RFdiffusion often works with coordinates for the first 14 atoms (`N_HEAVY`) or even up to 27 atoms (`allatom_mask`, used in `chemical.py` to map atom names), depending on the context (e.g., predicting backbone vs. full sidechains).
*   **3D Coordinates (xyz):** The most fundamental representation is a list of (x, y, z) coordinates for each atom. A protein of length `L` with `N_atoms` per residue would be represented as a tensor (like a multi-dimensional array) of shape `(L, N_atoms, 3)`. The first dimension indexes the residue, the second indexes the atom within that residue (e.g., index 0 for N, 1 for Cα, 2 for C, 4 for Cβ, etc.), and the third dimension holds the (x, y, z) coordinates.
    *   In RFdiffusion's PyTorch tensors, this shape might be `(Batch_size, L, N_atoms, 3)`.
*   **Backbone Frames:** The N, Cα, and C atoms of a residue define a local coordinate system or "frame." This frame describes the position and orientation of that residue in 3D space, relative to its neighbors. These frames are crucial for describing rotations. The function `rigid_from_3_points` (`rfdiffusion/util_module.py` and `rfdiffusion/kinematics.py`) calculates this frame (a rotation matrix R and a translation vector T) from the N, Cα, and C coordinates.

    ```python
    # rfdiffusion/util_module.py (Simplified rigid_from_3_points)
    def rigid_from_3_points(N, Ca, C, non_ideal=False, eps=1e-8):
        # N, Ca, C - [B,L, 3] coordinates
        # ... calculate e1, e2, e3 (orthogonal basis vectors) from N, Ca, C ...
        R = torch.cat(
            [e1[..., None], e2[..., None], e3[..., None]], axis=-1
        )  # [B,L,3,3] - rotation matrix
        # ... (optional non_ideal logic) ...
        return R, Ca # Return rotation matrix and translation (using Ca as the origin)
    ```
    This `R` and `T` (here, the Ca position) form a `rigid` body transformation. The Denoiser and Model often work with these rigid transformations or coordinates derived from them.

### 2. Kinematics: Analyzing and Moving Structures

Kinematics provides the mathematical tools to calculate geometric properties and apply transformations.

*   **Distances:** Calculating the distance between any two atoms is a basic operation. This is done using the Euclidean distance formula in 3D, often implemented efficiently for pairs of atoms.
    ```python
    # rfdiffusion/kinematics.py (Simplified)
    def get_pair_dist(a, b):
        # a,b : pytorch tensors of shape [batch,nres,3] or [batch, n_atoms, 3]
        # Uses torch.cdist for efficient pairwise distance calculation
        dist = torch.cdist(a, b, p=2)
        return dist # Returns distances [batch, nres, nres] or [batch, n_atoms, n_atoms]
    ```
    This is used for calculating distances between Cβ atoms in `xyz_to_c6d` (`rfdiffusion/kinematics.py`) or between atoms for guiding potentials.
*   **Angles:** Protein structure is defined by bond lengths (fairly fixed), bond angles (fairly fixed within limits), and dihedral angles (very flexible, defining rotation around a bond).
    *   **Planar Angles:** Angle between three consecutive atoms (A-B-C). Calculated using the dot product of vectors B-A and B-C. `get_ang` in `kinematics.py` does this.
    *   **Dihedral Angles:** Angle between the planes defined by four consecutive atoms (A-B-C-D). This describes the rotation around the B-C bond. `get_dih` in `kinematics.py` calculates this.
    ```python
    # rfdiffusion/kinematics.py (Simplified get_dih)
    def get_dih(a, b, c, d):
        # a,b,c,d : tensors of shape [batch, nres, 3]
        # ... calculate vectors b-a, c-b, d-c ...
        # ... calculate normal vectors to planes (b-a, c-b) and (c-b, d-c) ...
        # ... use atan2 with dot and cross products of normals to get angle ...
        return output # Returns dihedral angle [batch, nres]
    ```
    Dihedral angles (phi, psi, omega for the backbone, chi angles for sidechains) are fundamental to protein conformation.
*   **Transformations:** Moving parts of the protein involves **translations** (shifting) and **rotations** (turning). These are often represented using **rigid body transformations** (combining a rotation and a translation), which can be applied using matrix multiplication, especially with 4x4 homogeneous coordinates.
    ```python
    # rfdiffusion/util_module.py (Simplified make_rotX, rotates around X axis)
    def make_rotX(angs, eps=1e-6):
        # angs: [B, L, 2] tensor of (cos(angle), sin(angle))
        # ... creates a 4x4 rotation matrix based on angles ...
        # Returns a 4x4 transformation matrix (rotation around X, zero translation)
        return RTs # [B, L, 4, 4]
    ```
    Functions like `make_rotZ`, `make_rot_axis` (for arbitrary axes) also create these transformation matrices. The `ComputeAllAtomCoords` module (`rfdiffusion/util_module.py`) uses chains of these transformations to build the full sidechain coordinates from backbone frames and predicted dihedral angles.

    ```python
    # rfdiffusion/util_module.py (Simplified ComputeAllAtomCoords.forward)
    class ComputeAllAtomCoords(nn.Module):
        # ... init loads reference positions/rotations ...
        def forward(self, seq, xyz, alphas, non_ideal=False, use_H=True):
            # seq: amino acid sequence [B, L]
            # xyz: backbone N, CA, C coords [B, L, 3, 3]
            # alphas: predicted torsion angles (cos, sin) [B, L, 10, 2]

            # 1. Get backbone frames (R, T) from N, CA, C coords
            Rs, Ts = rigid_from_3_points(xyz[...,0,:],xyz[...,1,:],xyz[...,2,:], non_ideal=non_ideal)
            # ... create initial 4x4 transformation matrix (RTF0) from Rs, Ts ...

            # 2. Build transformation matrices for each torsion angle
            # This involves combining base rigid transformations with rotation matrices
            # derived from predicted angles (alphas)
            RTF1 = torch.einsum('brij,brjk,brkl->bril', RTF0, self.RTs_in_base_frame[seq,0,:], make_rotX(alphas[:,:,0,:])) # Omega frame
            # ... similar calculations for Phi, Psi, Chi1-4 frames (RTF2 to RTF7), CB/CG bend/twist (RTF8) ...

            # 3. Stack frames (select relevant ones)
            RTframes = torch.stack((RTF0,RTF1,RTF2,RTF3,RTF4,RTF5,RTF6,RTF7,RTF8),dim=2)

            # 4. Transform ideal atom positions into the global frame
            # Use Einstein summation to apply the correct RTF matrix to each atom's ideal position
            xyzs = torch.einsum(
                'brtij,brtj->brti',
                RTframes.gather(2,self.base_indices[seq][...,None,None].repeat(1,1,1,4,4)), # Select correct RTF based on atom's base index
                self.xyzs_in_base_frame[seq] # Ideal position of atom relative to its base frame
            ) # Resulting shape [B, L, N_atoms, 4] (homogeneous coords)

            # Return resulting 3D coordinates (ignoring the 4th dimension)
            return RTframes, xyzs[...,:14,:3] # Return heavy atom coords
    ```
    This calculation translates from an internal representation (predicted torsion angles relative to local frames) back to global 3D coordinates (`xyzs`).

## How RFdiffusion Uses Representations & Kinematics

Protein Representations & Kinematics are the foundational language RFdiffusion uses internally.

*   The **[Inference Runner/Sampler](01_inference_runner_sampler_.md)** manages the overall process, storing and passing around the protein structure using the defined coordinate or frame representations.
*   The **[Contig Map](02_contig_map_.md)** operates at a higher level (defining segments), but ultimately maps residue indices from an input PDB to indices in the generated structure. The masks it generates (`diffusion_mask`) are applied to the coordinate representations to indicate which residues are fixed.
*   The **[RFdiffusion Model](04_rfdiffusion_model_.md)** takes the current noisy structure coordinates (`x_t`, often backbone N, Cα, C and Cβ) and sequence representation as input. Its internal layers ([SE(3)-Transformer Network](08_se_3__transformer_network_.md) etc.) reason about these 3D positions and orientations. The model predicts relative rotations and translations (`R`, `T` from `simulator`) and possibly predictions of the final coordinates (`px0`). These outputs are all in terms of protein representations and kinematics.
*   The **[Diffusion Process](05_diffusion_process_.md)** is defined mathematically on these representations. Noise is added to coordinates (Euclidean) and rotations (IGSO(3)).
*   The **[Denoiser Logic](06_denoiser_logic_.md)** receives the current noisy coordinates (`xt`) and the model's predicted coordinates/frames (`px0`). It uses kinematic calculations (like those in `get_next_ca` and `get_next_frames` which build on `rigid_from_3_points` and the Diffusion Math) to determine the exact translation and rotation updates needed for each residue to move from `x_t` to `x_t-1`. It then applies these kinematic updates to the current representation. The gradients from [Guiding Potentials](03_guiding_potentials_.md) are also applied as translations to the coordinates within the Denoiser.

Here's how the Denoiser Logic specifically relies on these concepts:

```mermaid
sequenceDiagram
    participant R as Sampler (Runner)
    participant D as Denoiser Logic (get_next_pose)
    participant RepsKin as Protein Reps & Kinematics (math functions & data structures)
    participant M as RFdiffusion Model (px0)
    participant P as Potential Manager (gradients)

    R->>D: Need x_t-1 from x_t, px0, t
    D->>RepsKin: Get current coords (xt)
    Note over RepsKin: xt is (L, 14, 3) float tensor
    D->>M: Get predicted coords (px0)
    Note over M: px0 is (L, 14, 3) float tensor

    D->>RepsKin: Calculate current backbone frames/rigid bodies from xt (rigid_from_3_points)
    RepsKin-->>D: Current Rigid bodies (R, T)

    D->>RepsKin: Calculate translation update based on xt, px0, diffusion math (get_next_ca uses Euclidean math)
    RepsKin-->>D: Translation delta (ca_deltas)

    D->>RepsKin: Calculate rotation update based on xt, px0, diffusion math (get_next_frames uses IGSO3 math)
    RepsKin-->>D: New backbone frames (frames_next)

    D->>P: Get potential gradient at xt (get_potential_gradients)
    P-->>D: Gradient (grad_ca)

    D->>D: Combine translation delta + potential gradient

    D->>RepsKin: Apply combined delta to frames_next
    Note over RepsKin: Uses matrix ops to translate coordinates within new frames

    D-->>R: Return x_t-1
    Note over R: x_t-1 is (L, 14, 3) float tensor for next step
```

Every step of transforming the protein structure, from the initial noisy state to the final refined output, involves applying kinematic transformations (translations and rotations) to the protein's representation (atom coordinates and backbone frames).

## Connecting the Concepts

Here's a summary of how Protein Representations & Kinematics underpin other RFdiffusion components:

| Component                       | Chapter                                 | How it relates to Protein Reps & Kinematics                                                                 |
| :------------------------------ | :-------------------------------------- | :---------------------------------------------------------------------------------------------------------- |
| **Inference Runner/Sampler**    | [Inference Runner/Sampler](01_inference_runner_sampler_.md) | Manages the tensors representing the protein structure throughout the diffusion loop.                             |
| **Contig Map**                  | [Contig Map](02_contig_map_.md)         | Defines segments and generates masks that are applied to the coordinate representation during processing.         |
| **Guiding Potentials**          | [Guiding Potentials](03_guiding_potentials_.md) | Calculate scores and gradients based on atom coordinates and apply forces (translations) via the Denoiser.      |
| **RFdiffusion Model**           | [RFdiffusion Model](04_rfdiffusion_model_.md) | Takes protein representations as input and predicts structural information (relative positions, orientations) using kinematic principles implicitly in its architecture. |
| **Diffusion Process**           | [Diffusion Process](05_diffusion_process_.md) | The mathematical framework for adding and removing noise, defined *on* the protein representations (coordinates, rotations). |
| **Denoiser Logic**              | [Denoiser Logic](06_denoiser_logic_.md) | Explicitly uses kinematics to calculate and apply the precise translation and rotation updates to the protein representation at each step. |
| **Protein Representations & Kinematics** | This Chapter                            | The fundamental language and tools for describing protein structures numerically and manipulating their positions and orientations. |
| **SE(3)-Transformer Network**   | [SE(3)-Transformer Network](08_se_3__transformer_network_.md) | A key part of the Model's architecture, specifically designed to process protein representations (coordinates, frames) in a way that respects 3D rotations and translations. |

Protein Representations & Kinematics provide the essential framework for all structural calculations and transformations within RFdiffusion.

## Conclusion

Protein Representations & Kinematics are the backbone (pun intended!) of how RFdiffusion understands and manipulates protein structures. By representing proteins as coordinates and frames, and using kinematic math to calculate distances, angles, and apply rigid body transformations, the software can numerically describe complex protein shapes and reason about how to move them. This fundamental understanding is essential for the Denoiser Logic to translate the model's predictions and diffusion math into actual structural updates during the generation process.

Now that we understand how proteins are represented and moved, let's look at the specialized neural network architecture within the [RFdiffusion Model](04_rfdiffusion_model_.md) that is particularly good at processing this 3D information: the **SE(3)-Transformer Network**.

[Next Chapter: SE(3)-Transformer Network](08_se_3__transformer_network_.md)

---

**References**: [[1]](https://github.com/RosettaCommons/RFdiffusion/blob/b44206a2a79f219bb1a649ea50603a284c225050/rfdiffusion/chemical.py), [[2]](https://github.com/RosettaCommons/RFdiffusion/blob/b44206a2a79f219bb1a649ea50603a284c225050/rfdiffusion/coords6d.py), [[3]](https://github.com/RosettaCommons/RFdiffusion/blob/b44206a2a79f219bb1a649ea50603a284c225050/rfdiffusion/kinematics.py), [[4]](https://github.com/RosettaCommons/RFdiffusion/blob/b44206a2a79f219bb1a649ea50603a284c225050/rfdiffusion/util.py), [[5]](https://github.com/RosettaCommons/RFdiffusion/blob/b44206a2a79f219bb1a649ea50603a284c225050/rfdiffusion/util_module.py)