# Image Multiplexer
Mix and match channels of several images into one new image.

![Example](./images/Example1.png)

Useful for packing single-channel textures (roughness, metalness, ambient occlusion) into one file, so a renderer loads one texture instead of three.

## Usage

```
imgmltplx <pattern> <image1> <image2> <image3> [image4] [output]
```

The pattern has three or four letters from `R`, `G`, `B`, `A`. The n-th letter
says which channel of the n-th image becomes the n-th channel of the output.

| Command | Output R | Output G | Output B | Output A |
|---|---|---|---|---|
| `imgmltplx RRR ao.png rough.png metal.png` | `ao.R` | `rough.R` | `metal.R` | 255 |
| `imgmltplx ABAR a.png b.png c.png d.png` | `a.A` | `b.B` | `c.A` | `d.R` |

All input images must have the same dimensions, and the pattern length must
match the number of images. Requesting `R`, `G` or `B` from a grayscale image
uses its gray value for all three channels; requesting `A` from an image without
alpha gives 255.

The result is written as an 8-bit RGBA PNG. 16-bit inputs are reduced to 8 bits
per channel. Without an explicit output argument, the result is written to
`result_combined.png` in the current directory; a different path can be given
as the last argument. An existing output file is overwritten after a warning on
stderr, and a failed write exits with a non-zero status.

## Build

```
git clone https://github.com/BenCKB/ImageMultiplexer
cd ImageMultiplexer
cmake -B build
cmake --build build
```

The executable is `build/imgmltplx`. Precompiled binaries are on the
[releases page](https://github.com/BenCKB/ImageMultiplexer/releases).

## Tests

The integration tests need Python 3 (standard library only):

```
ctest --test-dir build --output-on-failure
```

## License:
ImageMultiplexer is licensed under the MIT license.

### Third Party:
* [stb](https://github.com/nothings/) (MIT/Public Domain) 
