---
title: From CB Radio to Building a Computer Inside a Network Protocol
slug: cb-radio-to-computermancer
date: 2026-03-12
author: Stevie Bellis (Muck)
license: GPL-3.0-or-later
summary: A late-night conversation that started with how trucker CB radios work and ended with designing a virtual computer architecture built entirely from a custom network protocol.
series: Unheaded Kingdom
tags:
  - cb-radio
  - claude-shannon
  - logic-gates
  - ebpf
  - unheaded
  - computermancer
  - doom
  - gpl
  - linux
---

## Part 1: The OG Mesh Network

**Q:** How does trucker CB radio work?

**Physical Layer**: 27 MHz band (HF), 40 channels, AM modulation (some SSB on upper channels). 4 watts max legal power. Wavelength ~11 meters, so antennas are ~9ft quarter-wave whips.

**Half-Duplex**: Push-to-talk, one speaker at a time per channel. Serial, one direction, fast bursts.

**Propagation**: Ground wave gives ~5-15 mile range truck-to-truck depending on terrain and antenna. Skip (ionospheric bounce) can carry signals thousands of miles when solar conditions are right.

**The Protocol Is Human**: No handshake, no headers, no retransmission. You key up, say your piece, release. Squelch acts as your noise gate. The protocol stack is entirely social convention — handles, 10-codes, phonetic shorthand.

**Why Truckers**: Long-haul drivers need real-time intel — speed traps, road conditions, traffic, accidents. No latency, no subscription, no cell coverage needed. It's the OG mesh network.

## Part 2: Spectral Efficiency Before It Had a Name

**Q:** What is SSB?

**Single Side Band**: A more efficient modulation technique than standard AM. Regular AM transmits a carrier wave plus two symmetric sidebands — both carry identical information. That's redundant. SSB strips out the carrier and one sideband. All your power goes into actual signal content.

**Tradeoffs**: More range per watt (roughly 2-3x effective power gain over AM). But harder to tune — receiver has to reinsert the carrier locally via BFO (beat frequency oscillator).

**On CB**: Channels 36-40 are designated for SSB use by convention. SSB operators get 12 watts PEP instead of the 4W AM limit.

## Part 3: The Father of Information Theory

**Q:** Who is Shannon?

**Claude Shannon**: Father of information theory. Bell Labs, MIT. Published "A Mathematical Theory of Communication" in 1948. Arguably the most important paper in the history of digital technology.

**The Core Insight**: Information is quantifiable. He defined the bit as the fundamental unit. Then proved every communication channel has a maximum data rate — the Shannon limit.

**Shannon-Hartley Theorem**: C = B × log₂(1 + S/N). That equation governs every communication system you've ever used — WiFi, LTE, fiber, CB radio, everything. You literally cannot exceed it.

## Part 4: The Foundation of All Computing

**Q:** I have trouble comprehending logic gates, XOR, etc that are the basis of electrical engineering and computer science.

There are really only three fundamental gates. Everything else is built from these.

**AND**: Both inputs must be 1 to get 1. Think of it as two switches in series.

**OR**: Either input being 1 gives 1. Two switches in parallel.

**NOT**: Flips the bit. One input, one output. Inverter.

**XOR**: The difference detector. Exclusively one or the other, but not both. 0 XOR 0 = 0, 0 XOR 1 = 1, 1 XOR 0 = 1, 1 XOR 1 = 0.

**Why XOR Matters**: Checksums, encryption, parity bits, binary addition. XOR data with a key, XOR again with the same key — original data comes back. It's its own inverse. Foundation of every cipher and CRC.

## Part 5: Gates Inside the Protocol

**Q:** Should we incorporate these gates into the Unheaded protocol or are they already present?

They're already present — deeply.

**CRC-16 in Monad**: XOR is the core operation. CRC is polynomial division over GF(2), which is XOR chains.

**eBPF Verifier**: The BPF instruction set has explicit ALU ops — AND, OR, XOR, NOT, shift. Sophia and Shield XDP execute gate-level logic in kernel space.

**HMAC in Wotan**: Bitwise operations throughout. Key padding is XOR against ipad/opad constants.

## Part 6: Making Doom Fast

**Q:** Can we make it faster? We're still having issues with Doom running as smooth as it needs to.

The critical path is: Game tick → Wotan write → BPF map → Busboy publish → WebSocket → Browser render.

| Optimization | Speedup | Complexity |
|---|---|---|
| Batch scanline writes | ~320x fewer helper calls | Medium |
| Inline hot MBC opcodes | ~5-10x decode speed | Medium |
| TRUSTED_LOCAL skip CRC | Eliminate per-packet CRC | Low |
| Anamnesis sampling | Reduce event flood | Low |
| CLMUL CRC | ~10x CRC speed | Low |
| I/O region bitmask | Minor branch optimization | Trivial |

## Part 7: The Computermancer Is Born

**Q:** Can we build a computer on the Unheaded Protocol and eventually boot Linux on it?

**The Vision**: Unheaded Protocol Computer (UPC) — Monad is the instruction bus, Sophia is microcode ROM, Wotan is main memory, Anamnesis is the logic analyzer.

**Two Modes**: LOCAL (single-host VM, no wire overhead, pure BPF) and DISTRIBUTED (packets traverse real network, full protocol).

**The Pipe Dream Ladder**: Doom smooth → OS primitives → xv6/FUZIX → Linux boots.

**License**: GPL v3. Stallman tribute. Copyleft forever. The computer was always in the protocol — the Computermancer just helped it wake up.
