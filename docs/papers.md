# Related work

Papers and tools that shape this project, grouped by the phase where they
matter most. Each entry says how it relates to what we do.

> Bibliographic details were written from memory. Verify each one against the
> publisher's page before citing it in the write-up.

## Firmware and hardware (Phase 0)

- **Espressif, esp-csi** (GitHub repository `espressif/esp-csi`). Official ESP32
  CSI examples and tools. Our firmware is derived from its `get-started`
  examples (D-001, D-004).
- **S. M. Hernandez and E. Bulut, "Lightweight and Standalone IoT Based WiFi
  Sensing for Active Repositioning and Mobility", IEEE WoWMoM 2020.** The paper
  behind ESP32-CSI-Tool, the most cited ESP32 CSI firmware. We evaluated and
  rejected it for this setup (ESP-IDF v4.3 only, D-001); cite it when describing
  the hardware choice and comparing with prior ESP32 work.

## Foundations (read first)

- **Y. Ma, G. Zhou, S. Wang, "WiFi Sensing with Channel State Information: A
  Survey", ACM Computing Surveys, 2019.** The best single introduction: signal
  processing, features and learning methods for CSI sensing, with a taxonomy
  that will help structure our related-work section.
- **D. Halperin, W. Hu, A. Sheth, D. Wetherall, "Tool Release: Gathering 802.11n
  Traces with Channel State Information", ACM SIGCOMM CCR, 2011.** The Intel 5300
  CSI tool that started the field (3 antennas, 30 subcarrier groups). Useful
  contrast: our ESP32 setup is cheaper and single-antenna, but gives more
  subcarriers (52 to 56).

## Motion and activity (Phase 2)

- **W. Wang, A. X. Liu, M. Shahzad, K. Ling, S. Lu, "Understanding and Modeling
  of WiFi Signal Based Human Activity Recognition" (CARM), ACM MobiCom 2015.**
  Links the speed of CSI changes to the speed of body movement (the CSI-speed
  model). It motivates frequency-domain features for telling walking from
  standing.

## Phase sanitisation and deep learning (Phases 1 and 2)

- **Y. Ma, G. Zhou, S. Wang, H. Zhao, W. Jung, "SignFi: Sign Language
  Recognition Using WiFi", Proc. ACM IMWUT (UbiComp), 2018.** Uses amplitude and
  sanitised phase (linear-fit removal) with a CNN. It also reports the drop from
  lab to home environment, an early data point for our Phase 5 question.

## Cross-environment generalisation (Phase 5, research extension)

- **Y. Zheng, Y. Zhang, K. Qian, G. Zhang, Y. Liu, C. Wu, Z. Yang, "Zero-Effort
  Cross-Domain Gesture Recognition with Wi-Fi" (Widar3.0), ACM MobiSys 2019.**
  Derives the body-coordinate velocity profile (BVP) from Doppler measured on
  several links: a feature designed to be independent of room, position and
  orientation. The key reference for environment-independent features, and for
  multi-link sensing (Phase 4). It used Intel 5300 cards with 3 antennas;
  whether a BVP-like feature survives single-antenna ESP32 links is an open,
  publishable question.
- **W. Jiang et al., "Towards Environment Independent Device Free Human Activity
  Recognition" (EI), ACM MobiCom 2018.** Adversarial domain adaptation for CSI
  activity recognition: the closest prior work to our DANN experiments.
- **Y. Ganin et al., "Domain-Adversarial Training of Neural Networks", JMLR,
  2016.** The DANN method: a feature extractor trained so that a domain
  classifier cannot tell source-room features from target-room features.

## Added 2026-12-22 (posture, distance and still-person studies)

arXiv entries were checked on arxiv.org (title and abstract) on 2026-12-22; the others are from the project's
literature pass and still need checking against the publisher's page.

- **F. Zhang, C. Wu, B. Wang, H.-Q. Lai, Y. Han, K. J. R. Liu, "WiDetect: Robust Motion Detection with a Statistical
  Electromagnetic Model", Proc. ACM IMWUT 3(3), art. 122, 2019 (DOI 10.1145/3351280; not yet checked).** The motion
  statistic is the lag-1 sample autocorrelation of the CSI power; with motion it tends to motion power / (motion +
  noise power), without motion it is centred near -1/T whatever the noise level. Our D-032 detector and the
  distance-ordering result of 2026-12-21 use exactly this statistic; cite it for both.
- **SA-WiSense, arXiv:2507.17623 (checked).** Single-antenna ESP32 respiration sensing: the cross-subcarrier CSI
  ratio cancels the per-packet random phase; subcarrier pairs chosen by sensing SNR; 91.2 % detection up to 8 m.
  Study 2's primary method.
- **"A Subcarrier-Aware Approach for Robust Respiratory Monitoring with Commodity Wi-Fi", arXiv:2608.25612 (checked).**
  Breathing-sensitive subcarriers selected and clustered; 97 % rate accuracy.
- **FarSense, arXiv:1907.03994 (checked).** CSI ratio of two antennas for long-range respiration sensing; needs two
  receive antennas, so cited only.
- **H. Wang, Y. Ge, I. W.-H. Ho, "Wall-Proximity Matters", arXiv:2412.13208 (checked)**, and **Wang et al.,
  "Placement Matters", Proc. ACM IMWUT 2022 (not yet checked).** Sensing-coverage models (dynamic-path power against
  the target's distances to transmitter and receiver; devices near walls). Study 3's physical rule; it failed here
  through closed doors with boards outside the rooms.
- **Depatla and Mostofi, "Crowd Counting Through Walls Using WiFi", arXiv:1711.05837 (checked).** RSSI-based counting
  through walls; for the people-count phase.
- **"A Survey on Wi-Fi Sensing Generalizability", arXiv:2503.08008 (checked)**, and **FewSense, arXiv:2203.02014
  (checked).** Cross-domain generalisation and few-shot adaptation; for cross-site work (D-035). Our per-session
  normalisation result (rooms 28 of 28 walks across sessions) belongs in this discussion.
- **Yang et al., "Door-Monitor: Counting In-and-Out Visitors With COTS WiFi Devices", IEEE IoT-J 7(3), 2020**, and
  **Tian et al., "A People-Counting and Speed-Estimation System Using Wi-Fi Signals", Sensors 21(10):3472, 2021 (both
  not yet checked).** Both sense a person passing a doorway with devices at the door; our Study 1 looked instead for
  the lasting change a door leaves on a board outside a closed room.

## Added 2026-12-22 night (still person, cold start, counting)

Checked by web search on 2026-12-22 (titles, authors, venue as stated; volume and pages only where shown).

- **F. Zhang, C. Wu, B. Wang, M. Wu, D. Bugos, H. Zhang, K. J. R. Liu, "SMARS: Sleep Monitoring via Ambient Radio
  Signals", IEEE Transactions on Mobile Computing, 2021 (volume and pages not confirmed; preprint
  ct.cswu.me/papers/tmc19_smars.pdf).** Breathing from the autocorrelation of the CSI power over lags of seconds (a peak
  at one breath's lag) and maximal-ratio combining of subcarriers weighted by their lag-1 value; detects a sitting
  person's breathing through walls at several metres with 2x3 antennas at 5.8 GHz, 40 MHz. Study 2b (amendment 6)
  used the method on our single-antenna 2.4 GHz links: failed (AUC 0.74).
- **B. Korany and Y. Mostofi, "Counting a Stationary Crowd Using Off-the-Shelf WiFi", ACM MobiSys 2021, DOI
  10.1145/3458864.3468012.** Seated people counted from their natural fidgets with one link and no training, through
  walls, via a queuing model of fidget periods. The silent share P0 and N = ln P0(N) / ln P0(1) in the next session's
  helper block come from this model.
- **M. Torun, A. Parsay, Y. Mostofi, "Fast and Robust Stationary Crowd Counting with Commodity WiFi", arXiv:2507.14309
  (IEEE Journal of Selected Areas in Sensors format).** The same idea with an amplitude-aware statistic; for the
  helper block.
- **Y. Liu, T. Wang, Y. Jiang, B. Chen, "Harvesting Ambient RF for Presence Detection Through Deep Learning",
  arXiv:2002.05770.** Presence from CSI with a CNN; a fully still person is missed, natural movements are detected.
  Agrees with our finding that natural, not frozen, resting is what can be seen.
- **Y. Hu, G. Zhu, B. Wang, K. J. R. Liu, "Robust Proximity Detection using On-Device Gait Monitoring",
  arXiv:2404.19182 (IEEE World Forum on IoT).** Proximity of a moving person from the correlation of adjacent
  subcarriers and gait features; same group as WiDetect. Not yet tried on our data (adjacent-subcarrier
  correlation is still open).
- **M. Portner, F. Gringoli, M. Hollick, A. Asadi, "Same Signal, Different Story: Demystifying Receiver Effects in Wi-Fi
  Channel State Information", arXiv:2605.26836 (May 2026; not opened here).**
  Repeated packets in a controlled setup: amplitude noise of per-packet normalised CSI about 0.035-0.037 per subcarrier
  on an ESP32-S3 (about -29 dB), against 0.004 on an Intel AX210. Our per-field floor over the air (-27 to -29 dB per
  subcarrier on the classic ESP32) agrees.

## Added 2026-12-23 (distance: what others do, applied to our data and tonight's tests)

- **Y. Hu, G. Zhu, B. Wang, K. J. R. Liu, "Robust Proximity Detection using On-Device Gait Monitoring", arXiv:2404.19182
  (2024).** Read by a helper (HTML version).
  - The proximity feature F_p (eq. 4) is the mean, over adjacent subcarrier pairs, of the correlation of the power
    response G = |H|^2, after a normalisation and a Hampel filter. Its window and correlation type are not stated.
  - F_s is F_p's slope. Speed comes from R_G = g(f) J0(k v dt) (eq. 5); gait from the speed's peaks (eqs. 6-7).
  - A four-state machine (Faraway / Approaching / Near / Leaving), with thresholds set empirically. Near is 1.5 m; it
    holds Near while no gait is seen.
  - 5.18 GHz, 40 MHz, 1,500 Hz sounding down to 30 Hz; IA 92.5 %.
  - Used here: F_p and F_s as frozen readings in tonight's DM, DH and DW (plan T) and in R1.
  - Our finding: on our 20 MHz links F_p tracks our fast level (Spearman +0.98 on 21 December's circles). Across
    CSI-Bench's homes it does no better than the fast level (R1).
- **F. Zhang, C. Chen, B. Wang, K. J. R. Liu, "WiSpeed", arXiv:1712.00348.** Read by a helper.
  - The ACF of the power response for a moving scatterer follows sin(kv tau)/(kv tau) (eq. 5; k = 2 pi f / c).
  - Speed v = 0.54 lambda / tau at the first local peak of the ACF's differential.
  - 1,500 Hz, 5.805 GHz, 40 MHz; walking-distance error about 5 %.
  - Our finding (23 December): at 100 packets a second on our links the estimator is decided by noise (empty windows
    give the same "speed"). S5's half-decay lag of R(k)/R(1) is used instead in tonight's DW.
- **CSI-Bench, arXiv:2505.21866** (already listed for its data).
  - Its four distance classes (0.5-3.5 m), as published: 77.5 % in the same places (86.4 % multi-task); 29.7 % in a new
    environment, 30.7 % on a new device, 30.3 % for a new user.
  - R1 sets our untrained readings beside these: 0.33 / 0.33, and 0.46 with one known walk at set-up.
- **Named, not opened here:**
  - "Placement Matters" (IMWUT 2022) and "Wall-Proximity Matters" (arXiv:2412.13208): the movement signal falls with
    the product of the distances to sender and receiver. This is the model behind DM's cut-offs.
  - Widar2.0, and "Rethinking RSSI for WiFi Sensing" (arXiv:2602.14004; 0.8-0.9 m median error): angle, delay and
    Doppler tracking. These need several receive antennas on one receiver, so they are not possible on our boards.
