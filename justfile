# `just check` is what CI's lint job runs (lint.yml, recipe: check). The built-in Rust checks
# also lint the separate fuzz crate, which has no lockfile and needs nightly, so this recipe
# checks the main crate only.
check:
    cargo fmt --check
    cargo clippy --all-targets --all-features -- -D warnings
