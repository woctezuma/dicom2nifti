# -*- coding: utf-8 -*-
"""
dicom2nifti

@author: abrys
"""

import io
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from unittest import mock

import tests.test_data as test_data
from dicom2nifti import __main__ as cli
from dicom2nifti import settings


class TestConversionDicom(unittest.TestCase):
    def assert_conversion(self, input_directory, output_filename, *options):
        with tempfile.TemporaryDirectory() as output_directory:
            result = subprocess.run(
                [sys.executable, '-m', 'dicom2nifti', *options, input_directory, output_directory],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, msg=result.stdout + result.stderr)
            self.assertTrue(os.path.isfile(os.path.join(output_directory, output_filename)))

    def test_main_function(self):
        self.assert_conversion(test_data.SIEMENS_ANATOMICAL, '4_dicom2nifti.nii.gz')

    def test_gantry_option(self):
        for option in ('-G', '--allow-gantry-tilting'):
            with self.subTest(option=option):
                self.assert_conversion(test_data.FAILING_ORHTOGONAL, '4_dicom2nifti.nii.gz', option)

    def test_gantry_resampling(self):
        option_sets = (
            ('-G', '-r', '-o', '1', '-p', '-1000'),
            ('--allow-gantry-tilting', '--resample', '--resample-order', '1',
             '--resample-padding', '-1000'),
        )
        for options in option_sets:
            with self.subTest(options=options):
                self.assert_conversion(test_data.FAILING_ORHTOGONAL, '4_dicom2nifti.nii.gz', *options)

    def test_multiframe_option(self):
        for option in ('-M', '--allow-multiframe-implicit'):
            with self.subTest(option=option):
                self.assert_conversion(
                    test_data.PHILIPS_ENHANCED_ANATOMICAL_IMPLICIT,
                    '301_dicom2nifti.nii.gz',
                    option,
                )

    def test_compression_function(self):
        for option in ('-C', '--no-compression'):
            with self.subTest(option=option):
                self.assert_conversion(test_data.SIEMENS_ANATOMICAL, '4_dicom2nifti.nii', option)

    def test_reorientation_function(self):
        for option in ('-R', '--no-reorientation'):
            with self.subTest(option=option):
                self.assert_conversion(test_data.SIEMENS_ANATOMICAL, '4_dicom2nifti.nii.gz', option)


class TestCommandLineOptions(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.input_directory = os.path.join(self.temporary_directory.name, 'input')
        self.output_directory = os.path.join(self.temporary_directory.name, 'output')
        os.mkdir(self.input_directory)
        os.mkdir(self.output_directory)
        self.original_settings = {name: getattr(settings, name) for name in cli._CLI_SETTINGS}

    def tearDown(self):
        for name, value in self.original_settings.items():
            setattr(settings, name, value)
        self.temporary_directory.cleanup()

    def arguments(self, *options):
        return [*options, self.input_directory, self.output_directory]

    def current_settings(self):
        return {name: getattr(settings, name) for name in cli._CLI_SETTINGS}

    def test_inconsistent_slice_increment_option(self):
        for option in ('-I', '--allow-inconsistent-slice-increment'):
            with self.subTest(option=option):
                settings.enable_validate_slice_increment()

                def check_conversion(*args):
                    self.assertFalse(settings.validate_slice_increment)

                with mock.patch.object(cli.convert_directory, 'convert_directory') as convert:
                    convert.side_effect = check_conversion
                    self.assertEqual(cli.main(self.arguments(option)), 0)

                convert.assert_called_once_with(self.input_directory, self.output_directory, True, True)
                self.assertTrue(settings.validate_slice_increment)

    def test_zero_resampling_options(self):
        settings.set_resample_spline_interpolation_order(3)
        settings.set_resample_padding(-1000)

        def check_conversion(*args):
            self.assertEqual(settings.resample_spline_interpolation_order, 0)
            self.assertEqual(settings.resample_padding, 0)

        with mock.patch.object(cli.convert_directory, 'convert_directory') as convert:
            convert.side_effect = check_conversion
            self.assertEqual(cli.main(self.arguments('-o', '0', '-p', '0')), 0)

        self.assertEqual(settings.resample_spline_interpolation_order, 3)
        self.assertEqual(settings.resample_padding, -1000)

    def test_settings_are_restored_after_conversion_error(self):
        original_settings = self.current_settings()
        options = ('-G', '-I', '-S', '-M', '-r', '-o', '1', '-p', '-1000')

        with mock.patch.object(cli.convert_directory, 'convert_directory',
                               side_effect=RuntimeError('conversion failed')):
            with self.assertRaisesRegex(RuntimeError, 'conversion failed'):
                cli.main(self.arguments(*options))

        self.assertEqual(self.current_settings(), original_settings)

    def test_resample_order_rejects_out_of_range_values(self):
        for order in ('-1', '6'):
            with self.subTest(order=order):
                with mock.patch.object(cli.convert_directory, 'convert_directory') as convert:
                    with redirect_stderr(io.StringIO()):
                        with self.assertRaises(SystemExit) as raised:
                            cli.main(self.arguments('-o', order))

                self.assertEqual(raised.exception.code, 2)
                convert.assert_not_called()


if __name__ == '__main__':
    unittest.main()
