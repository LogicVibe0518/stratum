"""Stage 8: the shipped towers - 8-bit weights, full-precision maths (M17b).

    uv run --with onnx --with onnx_ir --with onnxscript --with onnxruntime==1.30.0 \
        python ml/photos/quantize_w8.py onnx/image-fp32.onnx onnx/image-w8b128.onnx

Why not int8 (stage 5)? Dynamic int8 also turns each layer's input into 8 bits. On the
photo tower that failed (outliers in the activations); on the text tower the numbers
depend on the CPU: worst cosine 0.995 on the Mac, 0.949 on an Intel server, 0.868 on an
x86 CPU without VNNI, where pairs of int8 products saturate in 16 bits. MatMulNBits keeps
only the weights in 8 bits (one scale per block of 128) and multiplies in float32, so the
answer is the same on every CPU: worst cosine 0.99997 (text) and 0.99983 (photos)
against the PyTorch reference, R@1 1.000 on cases.jsonl, at 296 MB instead of 813 MB.
"""

from __future__ import annotations

import collections
import sys

import onnx
from onnxruntime.quantization.matmul_nbits_quantizer import (
    DefaultWeightOnlyQuantConfig,
    MatMulNBitsQuantizer,
)

BITS, BLOCK = 8, 128


def main() -> None:
    source, target = sys.argv[1], sys.argv[2]
    config = DefaultWeightOnlyQuantConfig(
        block_size=BLOCK, is_symmetric=True, bits=BITS, accuracy_level=None
    )
    quantizer = MatMulNBitsQuantizer(
        onnx.load(source), bits=BITS, block_size=BLOCK, is_symmetric=True, algo_config=config
    )
    quantizer.process()
    onnx.save_model(quantizer.model.model, target)
    ops = collections.Counter(node.op_type for node in quantizer.model.model.graph.node)
    print(target, "MatMulNBits:", ops["MatMulNBits"], "MatMul left:", ops["MatMul"])


if __name__ == "__main__":
    main()
