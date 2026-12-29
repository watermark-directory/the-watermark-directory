import { PathLayer } from "@deck.gl/layers";
import { geographic, type Point } from "@watermark/core/airLayouts";
import type { DispersionField } from "@watermark/core/feeds";

// Join ordered fence samples without bridging separate rings or gaps.
export function airBoundary(field: DispersionField) {
  const points = field.boundary_m ?? [];
  if (points.length < 3) return [];
  const segments: Point[][] = [];
  const ends = [...points, points[0]];
  for (let i = 1; i < ends.length; i++) {
    const a = ends[i - 1],
      b = ends[i];
    if (Math.hypot(a[0] - b[0], a[1] - b[1]) > 40) continue;
    segments.push([geographic(field, a), geographic(field, b)]);
  }
  return [
    new PathLayer<Point[]>({
      id: "parcel-edge",
      data: segments,
      getPath: (p) => p,
      widthUnits: "pixels",
      getWidth: 1.25,
      getColor: [22, 50, 49, 210],
      capRounded: true,
    }),
  ];
}
