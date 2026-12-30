# Public and private product parity

From beta.5 onward, both repository lines advance together: the same product
version, executable code, tests, shared documentation and release behavior.
The private line preserves additional project origin and publication history.
Neither matching version numbers nor different Git commit IDs alone establish
product parity.

The read-only checker compares file inventories, executable status and content.
It includes non-ignored new files during development. Only these existing
provenance fields may differ:

- `project-definition.json`: repository identity, visibility and publication
  approval metadata; requirements and product scope still compare exactly.
- `docs/BACKLOG.md`: the single historical BL-008 project-origin line.
- `docs/BETA-4-ACCEPTANCE.md`: the historical commit, archive checksum and
  line-specific release link; all behavioral evidence still compares exactly.

There are no whole-file or runtime-code exclusions. Neutral repository
administration scripts are present in both lines. Their private-repository
guards remain in force; use the release procedure for public publication.
Private provenance is reviewed before transfer and never merged wholesale into
public history. Additional exceptions need a documented, reviewed policy
change, not a skipped check.

```sh
python3 scripts/check_repository_parity.py \
  --private /path/to/private-checkout --public /path/to/public-checkout
```

`./release.sh` requires `HACP_PEER_REPO` and checks both clean committed trees
before building or tagging. The same comparison must be run again after any
release-related edits and before pushing. Each repository also runs its own
complete validation and security scan. Git commit IDs and archive checksums
can differ because approved provenance differs; compare product contents.

REQ-Q-005 / AC-020: zero unexplained product or version differences.
DOM-R-022: only explicitly listed provenance fields may differ.
TC-032 tests positive comparison, code/version/docs drift, extra files,
incorrect line identity, dirty release candidates and symlink rejection.

The release gate is mandatory for maintainers of these two lines. A downstream
single-repository fork must deliberately adapt its own publication policy;
ordinary installation from a source archive does not require either checkout.

## Destination verification

The public checkout carries its declared public identity only. The comparison
reads the other identity from the private checkout and rejects any appearance
of that name in public file names or content before comparing provenance. The
public origin line must match the neutral approved wording. Each historical
release URL must match the owner and repository of its own line. Error output
withholds paths and contents.

A clean release comparison requires one matching origin per checkout. Install
the maintainer hooks with `git config --local core.hooksPath .githooks` on
both publishing checkouts. Run `python3 scripts/repository_target.py` from
each one. The verifier checks the effective fetch and push URLs and asks
GitHub for that exact repository's name, owner and visibility. A missing or
ambiguous response blocks publication. The pre-push hook checks the actual
destination and each selected ref. Every incoming commit must carry the
expected project identity. For an update, Git supplies the old destination
object ID. For a new ref the hook reads the verified remote's HEAD. Local
tracking refs never establish this boundary. Use complete checkouts.

For a public push, set `HACP_PEER_REPO` to the private checkout for that
command or store its path in the public checkout's local Git configuration:

```sh
git config --local hacp.privatePeer /path/to/other-repository
```

The hook checks destination ref names, all selected historical files and
paths, commit metadata and annotated tags for the private identifier and
disclosure indicators. The clean release gate checks the entire reachable
public history. A missing or unrelated peer blocks a public push. Keep the
peer location outside tracked files. Use authenticated GitHub CLI access
for the selected destination. Keep the two Git histories separate.
