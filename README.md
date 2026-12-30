# A product theorem for nearby nested hypersurfaces

**Raditya Muhyidin Wijaya** · Independent Researcher · [ORCID 0009-0000-7625-6596](https://orcid.org/0009-0000-7625-6596)  
30 December 2026 · Preprint Release (v1.0) · Nine pages

[Read the paper](paper/manuscript.pdf) · [LaTeX source](paper/manuscript.tex) · [Literature baseline](STAGE_B_LITERATURE_BASELINE.md) · [Verification record](code/verification_log.txt) · [Checksums](SHA256SUMS)

## Result and scope

Fix a bicollared topological embedding of a closed connected smooth manifold $N^n$ in $\mathbb R^{n+1}$, $n\ge1$. For every sufficiently uniformly close smooth embedding on the bounded side, the closed region between the two images is homeomorphic to $N\times[0,1]$. The proof works for a locally flat inner embedding. The tolerance depends on the outer embedding and measures distances between corresponding parameter points.

This addresses [John Samples's Question 3](https://mathoverflow.net/questions/500633/topological-isotopy-extension-theorem-for-hypersurfaces). It makes no assertion about extending a given isotopy, arbitrary nesting, or a smooth product. The proof in ambient dimension four has no condition on the fundamental group of $N$.

In ambient dimensions at least five, [Daverman and Venema, Theorem 7.3.11](https://webhomes.maths.ed.ac.uk/~v1ranick/papers/davenema.pdf#page=389), give a stronger product with controlled fibers. Dimensions two and three follow from classical results. The literature search found no exact statement in full four-dimensional generality. Priority remains unestablished. The [source comparison](STAGE_B_LITERATURE_BASELINE.md) records the antecedents, access limits and scope of that search.

## Reading guide

- Section 2 uses separation and a no-retraction argument to locate the entire region in the collar.
- Section 3 stretches the height and proves both track estimates in Proposition 3.1. The second homotopy first moves in the full cylinder.
- Section 4 closes both manifolds, applies controlled approximation, fixes an auxiliary band and cuts the manifolds back open. Ferry and Weinberger's Theorem 4 supplies the four-dimensional approximation result.
- Section 5 treats the plane, the locally flat two-sphere annulus and positive-genus surfaces. The last case uses Waldhausen's Proposition 5.4.

The paper discloses AI assistance. There is no Lean 4 formalization. The numerical checks illustrate estimates and the build checks establish reproducibility in the specified environment. Neither substitutes for expert review of the proof.

## Package and reproduction

The [compressed tar file](arxiv/topological-hypersurface-product-homeomorphism-arxiv.tar.gz) and [ZIP file](arxiv/topological-hypersurface-product-homeomorphism-arxiv.zip) each contain only the ASCII file named **manuscript.tex** at the root. The bibliography is inline.

In an empty folder containing the extracted source, use PowerShell with Tectonic 0.17.0 and the matching TeX resources.

~~~powershell
$env:SOURCE_DATE_EPOCH = '1798588800'
tectonic --keep-logs -Z deterministic-mode manuscript.tex
~~~

The epoch is midnight UTC on 30 December 2026. Different engine or resource versions can change the PDF bytes. The archived sources also passed a separate three-pass pdfLaTeX compatibility check with TeX Live 2026. The [distributed log](paper/manuscript.log) comes from Tectonic.

The [verification program](code/verify.py) requires Python 3.10 or later, pypdf, and Tectonic. The saved run used Python 3.14.8 and pypdf 6.20.1. Run from the package root. Executable names can be replaced by absolute paths.

~~~powershell
python code/verify.py --tectonic tectonic
python code/verify.py --tectonic tectonic --pdflatex pdflatex
~~~

The first command checks the manifest, validates source and PDF, tests the height map with exact rational arithmetic, and evaluates the two homotopies in a finite model on the boundary of a square times an interval. It then checks each archive's sole member and rebuilds in separate empty directories for byte comparison. The second command adds the pdfLaTeX test. Neither command changes the package.

To regenerate the distributed PDF, log, two archives, verification record and manifest after editing the source, add **--build** to the second command. The manifest covers every package file except itself. Its paths are relative to this directory.
