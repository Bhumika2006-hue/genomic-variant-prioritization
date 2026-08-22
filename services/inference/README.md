---
title: Locus Multimodal Inference
emoji: 🧬
colorFrom: green
colorTo: gray
sdk: docker
app_port: 7860
pinned: false
---

# Locus Multimodal Inference

Private authenticated backend for the Locus workspace. It verifies Firebase ID tokens, persists only within the isolated `locus/variant-prioritization` Firestore namespace, and serves a pinned research-only sequence baseline with explicit missing-modality handling. It must not fabricate predictions or fall back to unversioned weights. The current release is not a clinical decision tool; every result requires expert review.
