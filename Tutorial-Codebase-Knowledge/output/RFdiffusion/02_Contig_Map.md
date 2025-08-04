# Chapter 2: Contig Map

Welcome back! In [Chapter 1](01_inference_runner_sampler_.md), we met the **Inference Runner/Sampler**, the main "project manager" that orchestrates the RFdiffusion process, guiding it from a noisy state to a complete protein structure.

But the Runner needs instructions! It needs to know *what kind* of protein structure you want to generate. Do you want a completely new protein from scratch? Do you want to build a loop onto an existing structure? Do you want to fill in missing parts of a known protein?

This is where the **Contig Map** comes in.

## What's the Problem? Defining Your Design Goal

Imagine you have an existing protein structure, maybe from a PDB file. You want to keep specific parts of it exactly as they are, but you also need to design new protein segments that connect these fixed parts. For example, you might want to connect two separate pieces of a protein or bridge a gap in a structure.

How do you tell RFdiffusion:
1.  Which parts of the input structure to keep?
2.  Which parts to design completely (both structure and sequence)?
3.  How long the new designed parts should be?
4.  How these different parts should be ordered and connected?

The **Contig Map** is RFdiffusion's language for describing this specific design problem. It's like giving the Runner a detailed blueprint or recipe for the protein you want to build.

## The Core Concept: Segments and Connections

At its heart, the Contig Map is about defining a sequence of protein segments and how they relate to an input structure or how they should be generated. These segments can be:

*   **Fixed Segments:** Parts taken directly from your input PDB file. Their coordinates and sequence are *not* changed during the design process.
*   **Designed Segments:** New parts that RFdiffusion will create from scratch. Both their coordinates and sequence are generated.

The Contig Map uses a special string format to list these segments and indicate connections.

## The Contig String: Your Design Blueprint

You define your desired protein structure using a **contig string** provided via the command line, typically with the `--contigs` flag in `run_inference.py`.

Let's break down the simple but powerful syntax. The string is a sequence of segments separated by slashes `/`. A slash indicates a connection point between segments.

Each segment is described in one of two ways:

1.  **Fixed Segment (from Input PDB):** `[ChainID][StartResID]-[EndResID]`
    *   `[ChainID]`: The letter identifying the chain in your input PDB (e.g., `A`, `B`).
    *   `[StartResID]`: The residue number of the first residue you want to keep from that chain.
    *   `[EndResID]`: The residue number of the last residue you want to keep from that chain.
    *   Example: `A1-100` means "keep residues 1 through 100 from Chain A of the input PDB."

2.  **Designed Segment (generate from scratch):** `Length` or `MinLength-MaxLength`
    *   `Length`: A single number specifying the exact length of the segment to be designed.
    *   `MinLength-MaxLength`: A range specifying the minimum and maximum possible lengths for the segment. RFdiffusion will randomly pick a length within this range for each design run.
    *   Example: `25` means "design a new segment exactly 25 residues long."
    *   Example: `10-20` means "design a new segment, randomly choosing a length between 10 and 20 residues."

## Use Case Example: Designing a Loop

Let's use the loop design problem as our example: We have an input PDB file with Chain A, and we want to connect residue 100 to residue 150 with a new loop of about 15-20 residues. We want to keep residues 1-100 and 150-200 from the original chain.

Our contig string would look like this:

`A1-100 / 15-20 / A150-200`

Let's decode this:

*   `A1-100`: Keep residues 1 through 100 of Chain A from the input PDB. This is a **Fixed Segment**.
*   `/`: This marks a connection point. The designed segment will connect to `A1-100`.
*   `15-20`: Design a new segment with a random length between 15 and 20 residues. This is a **Designed Segment**.
*   `/`: This marks another connection point. The designed segment will connect to `A150-200`.
*   `A150-200`: Keep residues 150 through 200 of Chain A from the input PDB. This is another **Fixed Segment**.

So, the final generated protein structure will consist of:
1.  Residues A1-100 from your input PDB.
2.  A newly designed segment (loop) of length 15-20 residues.
3.  Residues A150-200 from your input PDB.

These three segments will be connected together in that order.

## How the Runner Uses the Contig Map

Remember from [Chapter 1](01_inference_runner_sampler_.md), the `Sampler` is initialized in `run_inference.py` using your configuration:

```python
# scripts/run_inference.py (Simplified)

# ...
# Initialize the sampler (this sets up everything)
sampler = iu.sampler_selector(conf)
# ...
```

Inside the `sampler.sample_init()` method, the `ContigMap` object is created based on the `--contigs` string and your input PDB:

```python
# rfdiffusion/inference/model_runners.py (Simplified Sampler.sample_init)

class Sampler:
    # ...

    def sample_init(self, return_forward_trajectory=False):
        # ... loads input PDB if provided ...

        # Create the object that understands protein constraints (ContigMap)
        self.contig_map = self.construct_contig(self.target_feats)
        # ... determines lengths, masks, etc. ...

        # ... rest of initialization ...
        return xT, seq_T
```

The `self.construct_contig` method (which uses the `ContigMap` class) takes your contig string and input PDB information and does the heavy lifting.

## What Happens Inside the ContigMap?

The `ContigMap` object's main job is to translate your simple contig string like `A1-100 / 15-20 / A150-200` into detailed internal instructions that RFdiffusion can understand.

Here's a simplified sequence of what the `ContigMap` object does during initialization:

```mermaid
sequenceDiagram
    participant S as Sampler
    participant CM as ContigMap Object
    participant Parse as Parse Contigs String
    participant Map as Create Mappings/Masks

    S->>CM: Create ContigMap(contig_string, parsed_pdb)
    CM->>Parse: Parse the contig_string (A1-100 / 15-20 / A150-200)
    Parse-->>CM: Segment details (type, origin, length)
    CM->>Map: Calculate total length, sample random length for designed parts (e.g., 17)
    Map-->>CM: Internal lists (Ref, Hal, RF indices) and Masks (Fixed/Designed)
    CM-->>S: ContigMap object with mappings and masks
```

Let's look at some simplified code snippets from `rfdiffusion/contigs.py` to see how this mapping happens.

First, the `__init__` method takes your inputs:

```python
# rfdiffusion/contigs.py (Simplified __init__)

class ContigMap:
    def __init__(
        self,
        parsed_pdb, # Info about your input PDB (coordinates, sequence, IDs)
        contigs=None, # Your contig string (e.g., 'A1-100 / 15-20 / A150-200')
        # ... other optional inputs ...
    ):
        # Store inputs
        self.parsed_pdb = parsed_pdb
        self.contigs = contigs

        # If contigs string is provided (common case)
        if contigs is not None:
            # This method parses the string and samples lengths for designed segments
            (
                self.sampled_mask,
                self.contig_length,
                self.n_inpaint_chains,
            ) = self.get_sampled_mask() # e.g., ['A1-100', '17-17', 'A150-200']

            # This method expands the sampled mask into detailed lists and masks
            (
                self.receptor, # Parts from other chains (advanced)
                self.receptor_hal,
                self.receptor_rf,
                self.inpaint, # Your segments (e.g., [('A', 1)...('A', 100), ('_', '_')...('_', '_'), ('A', 150)...('A', 200)] )
                self.inpaint_hal, # Mapping to new protein indices (e.g., [(A, 1)...(A, 100), (A, 101)...(A, 117), (A, 118)...(A, 168)])
                self.inpaint_rf, # RoseTTAFold-specific indices (don't worry about this for now)
            ) = self.expand_sampled_mask()

            # For simple single-chain design, 'ref' is the same as 'inpaint', 'hal' is 'inpaint_hal', etc.
            self.ref = self.inpaint
            self.hal = self.inpaint_hal
            self.rf = self.inpaint_rf
        # ... handle case where precise mappings are given directly (less common) ...

        # Create the main mask indicating which positions are from the PDB ('fixed')
        # This is True if the segment was NOT ('_', '_') in the 'ref' list
        self.mask_1d = [False if i == ("_", "_") else True for i in self.ref] # e.g., [T, T, ..., T, F, F, ..., F, T, T, ..., T]

        # Create masks for sequence and structure design
        # True means "don't design here" (fixed), False means "design here" (masked)
        self.inpaint_seq = np.array( # For loop example: [T, T, ..., T, F, F, ..., F, T, T, ..., T]
            [True if i != ("_", "_") else False for i in self.ref]
        )
        self.inpaint_str = np.array( # For loop example: [T, T, ..., T, F, F, ..., F, T, T, ..., T]
            [True if i != ("_", "_") else False for i in self.ref]
        )

        # ... handle provide_seq, secondary structure specification (more advanced) ...

```

The key outputs of the `ContigMap` object are:

*   **Internal lists (`ref`, `hal`, `rf`):** These map positions in the *generated* protein (`hal`) back to their origin in the *input* PDB (`ref`, `rf`). `("_", "_")` in `ref` means this position is a designed residue, not from the input PDB.
*   **Masks (`mask_1d`, `inpaint_seq`, `inpaint_str`):** These are boolean arrays the same length as the total protein being generated.
    *   `mask_1d`: `True` if the position corresponds to a residue from the input PDB, `False` if it's a designed residue.
    *   `inpaint_seq`: `True` if RFdiffusion should *keep* the sequence from the input PDB (or a manually specified sequence), `False` if it should *design* the sequence.
    *   `inpaint_str`: `True` if RFdiffusion should *keep* the structure from the input PDB, `False` if it should *design* the structure.

For our simple loop design example (`A1-100 / 15-20 / A150-200`), assuming a sampled length of 17:

*   The total length of the generated protein will be 100 (A1-100) + 17 (loop) + 51 (A150-200) = 168 residues.
*   The `ref` list will look like: `[('A', 1), ..., ('A', 100), ('_', '_'), ..., ('_', '_'), ('A', 150), ..., ('A', 200)]` (168 entries).
*   The `hal` list will look like: `[('A', 1), ..., ('A', 100), ('A', 101), ..., ('A', 117), ('A', 118), ..., ('A', 168)]` (168 entries, using the default output chain 'A').
*   The `mask_1d` will be `True` for the first 100 positions, `False` for the next 17, and `True` for the last 51.
*   `inpaint_seq` and `inpaint_str` will be the *same* as `mask_1d` in this simple case (fixed parts keep sequence/structure, designed parts get new sequence/structure).

These masks and mappings are then used by the Sampler throughout the diffusion process. For instance, during a `sample_step`, the Sampler uses these masks to tell the RFdiffusion model and the Denoiser which parts of the structure (`x_t`) correspond to fixed residues and which are currently noisy representations of designed residues.

## Other Contig Map Features (Briefly)

The Contig Map can handle more complex scenarios:

*   **Multiple Chains:** You can specify multiple chains from your input PDB and connect them with designed linkers, creating protein complexes or fusion proteins.
*   **Topology/Receptor Chains (`/0`):** You can indicate chains or parts of chains from the input PDB that should *not* be designed around, but are simply present as a context or "receptor" (e.g., for designing a binder to a fixed target). These are marked with `/0` in the contig string.
*   **Secondary Structure Specification:** For designed segments, you can optionally provide hints about desired secondary structure (`inpaint_str_helix`, `inpaint_str_strand`, `inpaint_str_loop`).

However, the fundamental principle remains the same: the contig string defines the segments, their origin (input PDB or designed), their length, and their connectivity, and the `ContigMap` object translates this into the internal masks and mappings RFdiffusion needs.

## Conclusion

The Contig Map is the essential step where you tell RFdiffusion *what* protein architecture you want to create. By defining fixed segments from an input PDB and specifying the lengths and connections of new designed segments, you provide the blueprint for the entire generation process. The `ContigMap` object parses this blueprint into internal masks and mappings used by the Sampler to guide the diffusion.

Now that you know how to define the basic structure you want, let's look at how you can add additional preferences or "forces" to guide the diffusion towards specific outcomes, like placing designed residues near a binding site. This is done using **Guiding Potentials**.

[Next Chapter: Guiding Potentials](03_guiding_potentials_.md)

---

**References**: [[1]](https://github.com/RosettaCommons/RFdiffusion/blob/b44206a2a79f219bb1a649ea50603a284c225050/rfdiffusion/contigs.py)