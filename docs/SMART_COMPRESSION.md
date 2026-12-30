# Smart Compression — Engineering Notes

Status: experimental implementation on the `feat/smart-quality-compression` branch.  
Baseline: v0.5.2.  
Goal: minimize output size while retaining a configurable minimum level of structural similarity to the source.

## User modes

- **Smart quality**: sample the source, search for the highest (smallest-file) CRF that meets the selected SSIM threshold, encode the complete video, then validate the complete output. If full-output SSIM is below the threshold, reduce CRF and re-encode, up to four full-output validation attempts.
- **Manual quality**: retain direct CRF control.
- **Target size**: retain existing two-pass bitrate mode. AV1 is not offered in this mode until its target-bitrate behavior is separately validated.

Smart-quality thresholds are currently:

| Profile | Minimum SSIM |
|---|---:|
| Smaller file | 0.990 |
| Balanced (default) | 0.995 |
| Higher quality | 0.997 |

These are engineering starting points, not universal perceptual guarantees. SSIM is a full-reference structural metric and may not perfectly track human perception, especially for film grain, animation, HDR, text and high-motion content. The UI shows both sample and full-output SSIM, and warns when the complete output does not meet the requested threshold.

The CRF search covers the practical encoder ranges: H.264/H.265 8–51 and VP9/AV1 8–63. This avoids prematurely stopping at a conservative CRF ceiling and allows strict quality profiles to search higher-quality settings. Full-output validation still controls the final result.

## Analysis pipeline

1. Probe duration, average frame rate and source pixel format with FFprobe.
2. Select a compatible output pixel format, retaining 10-bit input when the selected encoder supports it.
3. Extract five short, evenly distributed lossless FFV1 reference samples from the selected trim interval.
4. Binary-search CRF. Each candidate is encoded against the same reference frames and compared with SSIM after normalizing both streams to the same frame-index time base. The lowest score across samples is used as the candidate's acceptance score.
5. Encode the full video.
6. Validate full-output SSIM with frame-index normalization. If the threshold is missed, lower CRF and re-encode, up to four validation attempts. A warning is retained if the threshold still cannot be met.

Frame-index normalization is important: source containers and MP4 outputs can use different timestamp time bases even when their frame sequences are identical. Comparing raw timestamps can pair adjacent frames and produce a false quality score. Both streams are normalized to a common time base and frame-index cadence before SSIM comparison.

## Codec support

- H.264 / libx264: broad compatibility.
- H.265 / libx265: smaller files than H.264 in many cases; compatibility varies by device.
- VP9 / libvpx-vp9: WebM output.
- AV1 / libsvtav1: best compression potential among currently integrated software encoders, but significantly slower on CPU. Available only when FFmpeg reports the encoder; currently supported in MP4 and MKV quality modes.

AV1 is not automatically selected for every user. The application detects FFmpeg encoder availability at runtime and disables unavailable options. Target-size mode for AV1 remains intentionally unavailable.

## Pixel format and bit depth

The previous command builder always forced `yuv420p`, silently converting 10-bit sources to 8-bit. The new path probes the source format and retains supported 10-bit/12-bit formats where possible. If a selected encoder cannot retain the source chroma format, the safest supported 4:2:0 format at the same bit depth is selected where available. This behavior must remain covered by regression tests.

## Benchmark observations

An early CRF comparison using raw container timestamps was discarded as an acceptance benchmark: Matroska and MP4 can use different timestamp time bases, causing the SSIM filter to compare adjacent frames and report misleading scores. Current acceptance measurements normalize both streams to a common time base and frame-index cadence.

A full smart-mode integration run on an 8-second synthetic 720p test clip reduced the file from 16,362,832 bytes to 2,108,934 bytes (87.1% smaller). The selected AV1 CRF was 37; the worst sample SSIM was 0.99548 and the full-video, frame-index-normalized SSIM was 0.99612 against a 0.995 target. Total processing time was 86.5 seconds on the i7-10750H. This is a pipeline verification result, not a representative compression claim.

A separate 10-bit smoke test confirmed that `yuv420p10le` input remains `yuv420p10le` in AV1 MP4 output.

## Known limitations and next work

- SSIM is not VMAF. Current local FFmpeg build exposes SSIM and PSNR but not `libvmaf`; optional VMAF integration should be capability-detected when available.
- Five evenly distributed samples can still miss short, complex scenes. Full-output validation and bounded re-encoding are the safety net; scene-change/motion-aware sample selection is a future improvement.
- Full-output validation may add encoding time, especially with AV1. The quality profile intentionally favors fidelity over speed.
- HDR color primaries/transfer metadata and unusual chroma layouts require dedicated end-to-end fixtures before claiming full preservation.
- Hardware encoders are not selected automatically; hardware support requires runtime capability checks and quality-equivalent benchmarking.
