# Image Multiplexer
Mix and match channels of several images into one new image.

![Example](./images/Example1.png)

Useful for packing single-channel textures (roughness, metalness, ambient occlusion) into one file, so a renderer loads one texture instead of three.

## Usage

```
imgmltplx <pattern> <image1> <image2> <image3> [image4]
```

The pattern has three or four letters from `R`, `G`, `B`, `A`. The n-th letter
says which channel of the n-th image becomes the n-th channel of the output.

| Command | Output R | Output G | Output B | Output A |
|---|---|---|---|---|
| `imgmltplx RRR ao.png rough.png metal.png` | `ao.R` | `rough.R` | `metal.R` | 255 |
| `imgmltplx ABAR a.png b.png c.png d.png` | `a.A` | `b.B` | `c.A` | `d.R` |

The result is written to `result_combined.png` in the current directory as an
8-bit RGBA PNG. An existing file of that name is overwritten. Inputs are decoded
as 8-bit RGBA; 16-bit images are reduced to 8 bits per channel.

## Build

```
git clone https://github.com/BenCKB/ImageMultiplexer
cd ImageMultiplexer
cmake -B build
cmake --build build
```

The executable is `build/imgmltplx`. Precompiled binaries are on the
[releases page](https://github.com/BenCKB/ImageMultiplexer/releases).

## License:
ImageMultiplexer is licensed under the MIT license.

### Third Party:
* [stb](https://github.com/nothings/) (MIT/Public Domain) 
