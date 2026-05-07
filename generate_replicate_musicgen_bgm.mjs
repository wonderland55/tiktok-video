import { writeFile } from "fs/promises";
import { dirname } from "path";
import { fileURLToPath } from "url";
import Replicate from "replicate";

const __dirname = dirname(fileURLToPath(import.meta.url));

const outputPath =
  process.argv[2] ??
  `${__dirname}/integrated_runs/solar_led_ground_light_integrated/output/video/Solar_LED_Ground_Light_MUSICGEN_BGM.mp3`;

const prompt =
  process.argv[3] ??
  [
    "Instrumental only, no vocals.",
    "Warm cozy outdoor home garden commercial background music.",
    "Soft acoustic guitar, gentle marimba, light hand percussion, warm ambient pads.",
    "Premium lifestyle ad feeling, calm evening patio mood, optimistic and clean.",
    "Smooth continuous 56 second background track, seamless, no dramatic breaks, no lyrics.",
  ].join(" ");

if (!process.env.REPLICATE_API_TOKEN) {
  console.error("Missing REPLICATE_API_TOKEN environment variable.");
  process.exit(1);
}

const replicate = new Replicate();

const input = {
  prompt,
  model_version: "stereo-large",
  output_format: "mp3",
  normalization_strategy: "peak",
  duration: 56,
};

const output = await replicate.run(
  "meta/musicgen:671ac645ce5e552cc63a54a2bbff63fcf798043055d2dac5fc9e36a837eedcfb",
  { input },
);

const url = typeof output.url === "function" ? output.url() : String(output);
const response = await fetch(url);
if (!response.ok) {
  throw new Error(`Failed to download generated BGM: ${response.status} ${response.statusText}`);
}

await writeFile(outputPath, Buffer.from(await response.arrayBuffer()));
console.log(outputPath);
