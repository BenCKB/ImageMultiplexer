#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <string>
#include <utility>
#include <vector>

#define STB_IMAGE_IMPLEMENTATION
#define STB_IMAGE_WRITE_IMPLEMENTATION

#include "stb_image.h"
#include "stb_image_write.h"

typedef std::pair<unsigned int, std::string> Input;

void information() {
	std::cerr << "HELP: Image Multiplexer takes as input a pattern to select the channels of the images to later combine, followed by the list of image files. Optionally a output location can be chosen." << std::endl;
	std::cerr << std::endl << "Example:" << std::endl << "RRGB inputR.png inputG.png inputB.png inputA.png" << std::endl;
	std::cerr << std::endl << "This will take the red channel of inputR.png as the new red channel, the red channel of inputG.png as the new green channel, the green channel of inputB.png as the new blue channel and the blue channel of inputA.png as the new alpha channel." << std::endl;
	std::cerr << "Any combination of channels can be chosen. Three channel combinations will only require three input images. Images need to be the same size." << std::endl;
	std::cerr << "The result is written to result_combined.png unless a different output path is given as the last argument. An existing output file is overwritten." << std::endl;
}

int main(int argc, char* argv[]) {

	std::vector<Input> input;

	//Check input options
	if (argc < 5) { //[name, RGBA, R_image, G_image, B_image]
		std::cerr << "Invalid number of input parameters." << std::endl;
		information();
		return EXIT_FAILURE;
	}

	/* === Check Input === */
	std::string pattern = argv[1];

	//Check size of pattern
	if (pattern.size() < 3 || pattern.size() > 4) {
		std::cerr << "Invalid number of channels (" << pattern.size() << ") in pattern: " << pattern << std::endl;
		information();
		return EXIT_FAILURE;
	}

	//Collect channel-image combination from input
	for (std::size_t i = 0; i < pattern.size(); ++i) {
		if (i + 2 > static_cast<std::size_t>(argc - 1)) {
			std::cerr << "Not enough images supplied for number of arguments" << std::endl;
			return EXIT_FAILURE;
		}
		//Only allow red/green/blue/alpha channels
		if (pattern[i] == 'R') {
			input.push_back(Input(0, argv[i + 2]));
		}
		else if (pattern[i] == 'G') {
			input.push_back(Input(1, argv[i + 2]));
		}
		else if (pattern[i] == 'B') {
			input.push_back(Input(2, argv[i + 2]));
		}
		else if (pattern[i] == 'A') {
			input.push_back(Input(3, argv[i + 2]));
		}
		else {
			std::cerr << "Invalid channel \"" << pattern[i] << "\" in pattern: " << pattern << std::endl;
			information();
			return EXIT_FAILURE;
		}
	}

	//An optional argument after the input images selects the output path
	const std::size_t firstOptionalArgument = 2 + input.size();
	if (static_cast<std::size_t>(argc) > firstOptionalArgument + 1) {
		std::cerr << "Too many input parameters." << std::endl;
		information();
		return EXIT_FAILURE;
	}
	const std::string outputPath = (static_cast<std::size_t>(argc) == firstOptionalArgument + 1)
		? argv[firstOptionalArgument]
		: "result_combined.png";

#ifdef DEBUG
	std::cout << "Detected pattern: " << pattern << std::endl;
	for (const Input& i : input) {
		std::cout << "Using " << i.first << " channel of " << i.second << std::endl;
	}
#endif

	int width = -1;
	int height = -1;
#ifdef DEBUG
	int channels = -1;
#endif

	//Load every image with four channels forced so that every channel index in
	//the pattern is in bounds. Grayscale images are replicated across R, G and B
	//and images without an alpha channel get alpha 255.
	std::vector<unsigned char> result;

	for (std::size_t i = 0; i < input.size(); ++i) {
		int currentWidth = 0;
		int currentHeight = 0;
		int currentChannels = 0;
		unsigned char* data = stbi_load(input[i].second.c_str(), &currentWidth, &currentHeight, &currentChannels, 4);

		if (data == NULL) {
			std::cerr << "The image " << input[i].second << " couldn't be found or is invalid." << std::endl;
			return EXIT_FAILURE;
		}

		if (i == 0) {
			//Get result image dimensions from the first image and reserve memory
			width = currentWidth;
			height = currentHeight;
#ifdef DEBUG
			channels = currentChannels;
#endif

			if (width <= 0 || height <= 0
				|| width > std::numeric_limits<int>::max() / 4
				|| static_cast<std::size_t>(width) > std::numeric_limits<std::size_t>::max() / 4 / static_cast<std::size_t>(height)) {
				std::cerr << "The image " << input[i].second << " has invalid dimensions." << std::endl;
				stbi_image_free(data);
				return EXIT_FAILURE;
			}
#ifdef DEBUG
			std::cout << "Final image specs: (" << width << "w, " << height << "h) with " << channels << " 8-bit channels per pixel." << std::endl;
#endif
			//"height" rows and "width" columns of pixels of four 8-bit components.
			//     0        1        2        3        4        5        6        7
			// RRRRRRRR GGGGGGGG BBBBBBBB AAAAAAAA RRRRRRRR GGGGGGGG BBBBBBBB AAAAAAAA
			result.resize(static_cast<std::size_t>(width) * 4 * static_cast<std::size_t>(height));
		}
		else if (currentWidth != width || currentHeight != height) {
			std::cerr << "The image " << input[i].second << " is " << currentWidth << "x" << currentHeight
				<< " but the first image is " << width << "x" << height << ". Images need to be the same size." << std::endl;
			stbi_image_free(data);
			return EXIT_FAILURE;
		}

		//Copy values from channel defined in input[i].first to result image
		const std::size_t pixelCount = static_cast<std::size_t>(width) * static_cast<std::size_t>(height);
		for (std::size_t j = 0; j < pixelCount; ++j) {
			result[j * 4 + i] = data[j * 4 + input[i].first];
		}

		stbi_image_free(data);
	}

	//Add alpha if input only has three channels
	if (input.size() == 3) {
		const std::size_t pixelCount = static_cast<std::size_t>(width) * static_cast<std::size_t>(height);
		for (std::size_t j = 0; j < pixelCount; ++j) {
			result[j * 4 + 3] = 255;
		}
	}

	//Warn before overwriting an existing file
	if (FILE* existing = std::fopen(outputPath.c_str(), "rb")) {
		std::fclose(existing);
		std::cerr << "Warning: overwriting existing file " << outputPath << std::endl;
	}

	//Write output
	if (!stbi_write_png(outputPath.c_str(), width, height, 4, result.data(), width * 4)) {
		std::cerr << "Failed to write output image " << outputPath << std::endl;
		return EXIT_FAILURE;
	}

	return EXIT_SUCCESS;
}
