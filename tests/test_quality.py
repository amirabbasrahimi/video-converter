import unittest

from videoconverter.quality import (
    CRF_BOUNDS,
    SSIM_PATTERN,
    QualityOptimizationCancelled,
    _run_checked,
    sample_positions,
)


class QualityOptimizerTests(unittest.TestCase):
    def test_sample_positions_cover_early_middle_and_late_content(self):
        samples = sample_positions(60)
        self.assertEqual(len(samples), 5)
        starts = [start for start, _ in samples]
        self.assertLess(starts[0], starts[1])
        self.assertLess(starts[1], starts[2])
        self.assertTrue(all(length == 1.0 for _, length in samples))
        self.assertLessEqual(samples[-1][0] + samples[-1][1], 60)

    def test_short_video_sample_duration_is_bounded(self):
        samples = sample_positions(6)
        self.assertTrue(all(length <= 0.6 for _, length in samples))

    def test_rejects_too_short_or_invalid_duration(self):
        for duration in (0, -1, float("nan"), float("inf"), 0.3, 1.0):
            with self.subTest(duration=duration), self.assertRaises(ValueError):
                sample_positions(duration)

    def test_cancellation_is_checked_before_starting_a_process(self):
        with self.assertRaises(QualityOptimizationCancelled):
            _run_checked(["ffmpeg"], cancel_requested=lambda: True)

    def test_ssim_parser_extracts_overall_score(self):
        output = "[Parsed_ssim_0] SSIM Y:0.99 U:0.99 V:0.99 All:0.987654 (18.1)"
        self.assertEqual(SSIM_PATTERN.findall(output), ["0.987654"])

    def test_crf_bounds_cover_full_supported_encoder_ranges(self):
        self.assertEqual(set(CRF_BOUNDS), {"h264", "h265", "vp9", "av1"})
        self.assertEqual(CRF_BOUNDS["h264"], (8, 51))
        self.assertEqual(CRF_BOUNDS["h265"], (8, 51))
        self.assertEqual(CRF_BOUNDS["vp9"], (8, 63))
        self.assertEqual(CRF_BOUNDS["av1"], (8, 63))


if __name__ == "__main__":
    unittest.main()
