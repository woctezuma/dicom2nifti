# -*- coding: utf-8 -*-
"""
Command-line entry point for dicom2nifti.
"""
import argparse
import logging
import os
import sys

import dicom2nifti.convert_dir as convert_directory
import dicom2nifti.settings as settings

logger = logging.getLogger(__name__)

_CLI_SETTINGS = (
    'validate_slicecount',
    'validate_orthogonal',
    'validate_slice_increment',
    'validate_multiframe_implicit',
    'resample',
    'resample_padding',
    'resample_spline_interpolation_order',
)


def main(args=None):
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s'))
    logger.addHandler(handler)
    logger.setLevel(logging.WARNING)

    parser = argparse.ArgumentParser(
        description='dicom2nifti, convert dicom files into nifti format.')
    parser.add_argument('input_directory', type=str,
                        help='directory containing dicom files, can be nested')
    parser.add_argument('output_directory', type=str,
                        help='directory to store the nifti files')

    parser.add_argument('-G', '--allow-gantry-tilting', action='store_true',
                        help='allow the conversion of gantry tilted data (this will be '
                             'reflected in the affine matrix only unless resampling is enabled)')

    parser.add_argument('-I', '--allow-inconsistent-slice-increment', action='store_true',
                        help='allow the conversion of inconsistent slice increment data '
                             '(this will result in distorted images unless resampling is enabled)')

    parser.add_argument('-S', '--allow-single-slice', action='store_true',
                        help='allow the conversion of a single slice (2D image)')

    parser.add_argument('-r', '--resample', action='store_true',
                        help='resample gantry tilted data to an orthogonal image or '
                             'inconsistent slice increment data to a uniform image')

    parser.add_argument('-o', '--resample-order', type=int, choices=range(6),
                        help='order of the spline interpolation used during the resampling '
                             '(0 -> 5) [0 = NN, 1 = LIN, ....]')

    parser.add_argument('-p', '--resample-padding', type=int,
                        help='padding value to used during resampling to use as fill value')

    parser.add_argument('-M', '--allow-multiframe-implicit', action='store_true',
                        help='allow the conversion of multiframe data with implicit vr '
                             'transfer syntax (this is not guaranteed to work)')

    parser.add_argument('-C', '--no-compression', action='store_true',
                        help='disable gzip compression and write .nii files instead of .nii.gz')

    parser.add_argument('-R', '--no-reorientation', action='store_true',
                        help='disable image reorientation (default: images are reoriented '
                             'to LAS orientation)')

    parsed = parser.parse_args(args)

    if not os.path.isdir(parsed.input_directory):
        logging.info('ERROR: \'input_directory\' should be a valid path')
        logging.info('----------------------------------------------------\n')
        parser.print_help()
        return 2
    elif not os.path.isdir(parsed.output_directory):
        logging.info('ERROR: \'output_directory\' should be a valid path')
        logging.info('----------------------------------------------------\n')
        parser.print_help()
        return 2
    else:
        original_settings = {name: getattr(settings, name) for name in _CLI_SETTINGS}
        try:
            if parsed.allow_gantry_tilting:
                settings.disable_validate_orthogonal()
            if parsed.allow_inconsistent_slice_increment:
                settings.disable_validate_slice_increment()
            if parsed.allow_multiframe_implicit:
                settings.disable_validate_multiframe_implicit()
            if parsed.allow_single_slice:
                settings.disable_validate_slicecount()
            if parsed.resample:
                settings.enable_resampling()
            if parsed.resample_order is not None:
                settings.set_resample_spline_interpolation_order(parsed.resample_order)
            if parsed.resample_padding is not None:
                settings.set_resample_padding(parsed.resample_padding)
            convert_directory.convert_directory(parsed.input_directory,
                                                parsed.output_directory,
                                                not parsed.no_compression,
                                                not parsed.no_reorientation)
            return 0
        finally:
            for name, value in original_settings.items():
                setattr(settings, name, value)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
