"""Derive the italic source from the upright one.

    venv/bin/python sources/make_italic.py [output file] [angle]

Reads GroefSans.glyphspackage and writes GroefSans-Italic.glyphs next to it.
Run it again after changing the upright source, then rebuild the fonts. Edits
made by hand in the italic source are overwritten.

The italic is a sloped roman, as is usual for a grotesque, with corrections:

- round dots stay circles instead of turning into ovals;
- curves and diagonals get their stroke thickness back, because slanting makes
  strokes that lean one way heavier and the other way lighter;
- arrows stay upright.

Widths and kerning are those of the upright.
"""

import math
import sys
from pathlib import Path

import glyphsLib
import numpy as np
from glyphsLib.classes import GSComponent, GSNode, GSPath

SOURCES = Path(__file__).resolve().parent
ANGLE = 10
MIDDLE = 280  # half the x-height: slanting around it keeps letters centred
TINY = 15  # shorter edges are clipped corners, not strokes
JOINT = 2  # corners this close together belong to the same joint
MAX_DOT = 200  # larger circles are letters or symbols, not dots


def is_upright(glyph):
    return glyph.name == ".notdef" or "Arrow" in glyph.name


def points_of(path):
    return np.array([(node.position.x, node.position.y) for node in path.nodes], float)


def segments(path):
    """Return the path as lists of node indexes: [start, end] or 4 for a curve."""
    count = len(path.nodes)
    kinds = [node.type for node in path.nodes]
    on = [i for i in range(count) if kinds[i] != "offcurve"]
    result = []
    for start, end in zip(on, on[1:] + [on[0] + count]):
        result.append([i % count for i in range(start, end + 1)])
    return result


def curve_point(p, t):
    s = 1 - t
    return s**3 * p[0] + 3 * s * s * t * p[1] + 3 * s * t * t * p[2] + t**3 * p[3]


def flatten(path):
    """Edges of the path as an array of (x0, y0, x1, y1)."""
    points, line = points_of(path), []
    for segment in segments(path):
        p = points[segment]
        if len(segment) == 4:
            line += [curve_point(p, t / 12) for t in range(12)]
        else:
            line.append(p[0])
    line = np.array(line)
    return np.hstack([line, np.roll(line, -1, axis=0)])


def decompose(font, layer, transform=(1, 0, 0, 1, 0, 0)):
    """All outlines of a layer as new paths, with components resolved."""
    a, b, c, d, dx, dy = transform
    result = []
    for shape in layer.shapes:
        if isinstance(shape, GSPath):
            path = GSPath()
            path.closed = shape.closed
            nodes = [
                GSNode(
                    (
                        a * n.position.x + c * n.position.y + dx,
                        b * n.position.x + d * n.position.y + dy,
                    ),
                    n.type,
                    n.smooth,
                )
                for n in shape.nodes
            ]
            if a * d - b * c < 0:  # mirrored: restore the direction
                kinds = [node.type for node in nodes]
                on = [i for i, kind in enumerate(kinds) if kind != "offcurve"]
                for position, i in enumerate(on):
                    nodes[i].type = kinds[on[(position + 1) % len(on)]]
                nodes = nodes[::-1]
            path.nodes = nodes
            result.append(path)
        else:
            e, f, g, h, x, y = shape.transform
            inner = (
                a * e + c * f,
                b * e + d * f,
                a * g + c * h,
                b * g + d * h,
                a * x + c * y + dx,
                b * x + d * y + dy,
            )
            base = font.glyphs[shape.name].layers[layer.associatedMasterId]
            result += decompose(font, base, inner)
    return result


def thickness(point, inward, edges):
    """Distance from an outline point through the ink to the other side."""
    origin = point + inward * 0.5
    start, along = edges[:, :2], edges[:, 2:] - edges[:, :2]
    cross = inward[0] * along[:, 1] - inward[1] * along[:, 0]
    usable = np.abs(cross) > 1e-9
    start, along, cross = start[usable], along[usable], cross[usable]
    offset = start - origin
    distance = (offset[:, 0] * along[:, 1] - offset[:, 1] * along[:, 0]) / cross
    where = (offset[:, 0] * inward[1] - offset[:, 1] * inward[0]) / cross
    hit = (distance > 0) & (where >= 0) & (where < 1)
    # Overlapping outlines: the ink ends where the winding number drops to 0.
    order = np.argsort(distance[hit])
    turns = np.sign(cross[hit])[order]
    winding = turns.sum()  # the winding number at the origin, up to its sign
    for far, turn in zip(distance[hit][order], turns):
        winding -= turn
        if winding == 0:
            return far
    return None


def rests_on_stem(point, direction, edges):
    """Whether a curve touches a straight stem here and runs along it."""
    along = edges[:, 2:] - edges[:, :2]
    length = np.hypot(*along.T)
    long = length > 100
    along, offset = along[long] / length[long, None], point - edges[long, :2]
    aside = np.abs(offset[:, 0] * along[:, 1] - offset[:, 1] * along[:, 0])
    ahead = (offset * along).sum(axis=1)
    parallel = np.abs(along @ direction) > 0.999
    return bool(np.any(parallel & (aside < 3) & (ahead > 0) & (ahead < length[long])))


def is_dot(path):
    points = points_of(path)
    if len(points) != 12 or any(len(s) != 4 for s in segments(path)):
        return False
    width, height = np.ptp(points, axis=0)
    return abs(width - height) <= 3 and width <= MAX_DOT


def unit(vector):
    length = math.hypot(*vector)
    return vector / length if length else vector


def slant_path(path, edges, slope, stem):
    """Slant one path in place."""
    upright = points_of(path)

    def slanted(points):
        return points + np.outer(points[:, 1] - MIDDLE, (slope, 0))

    if is_dot(path):
        middle = (upright.min(axis=0) + upright.max(axis=0)) / 2
        return upright + (slope * (middle[1] - MIDDLE), 0)

    points = slanted(upright)

    def correction(middle, direction):
        """How far to move the outline outwards, and the slanted normal."""
        a, b = normal = np.array((direction[1], -direction[0]))
        ink = thickness(middle, -normal, edges)
        moved = np.array((a, b - slope * a))
        if ink is None:
            return 0, unit(moved)
        ink = min(ink, 1.4 * stem)
        wanted = 1 / math.sqrt(a * a * (1 + slope * slope) + b * b)
        return ink * (wanted - 1 / math.hypot(*moved)) / 2, unit(moved)

    parts = segments(path)
    result = points.copy()
    lines, curves = {}, {}
    for index, segment in enumerate(parts):
        p, q = upright[segment], points[segment]
        if len(segment) == 4:
            middle = curve_point(p, 0.5)
            direction = unit(p[3] + p[2] - p[1] - p[0])
            distance, normal = correction(middle, direction)
            curves[index] = (distance, normal)
        else:
            direction = unit(p[1] - p[0])
            distance, normal = 0, None
            if min(abs(direction)) > 0.15:
                distance, normal = correction((p[0] + p[1]) / 2, direction)
            lines[index] = [q[0], unit(q[1] - q[0]), distance, normal]

    # Where two curves meet smoothly, tilt their shared tangent so that the
    # correction swings evenly from one curve into the next.
    for index in curves:
        after = (index + 1) % len(parts)
        if after not in curves:
            continue
        before_handle, node, after_handle = parts[index][2], *parts[after][:2]
        one = points[node] - points[before_handle]
        two = points[after_handle] - points[node]
        if np.dot(unit(one), unit(two)) < 0.999:
            continue
        direction = unit(upright[after_handle] - upright[node])
        if rests_on_stem(upright[node], direction, edges):
            continue
        length = sum(
            np.linalg.norm(points[node] - curve_point(points[parts[i]], 0.5))
            for i in (index, after)
        )
        # Outwards is to the right of the direction of travel.
        turn = 1.57 * (curves[index][0] - curves[after][0]) / length
        turn = max(-0.15, min(0.15, turn))
        cos, sin = math.cos(turn), math.sin(turn)
        rotation = np.array(((cos, -sin), (sin, cos)))
        result[before_handle] = points[node] - rotation @ one
        result[after_handle] = points[node] + rotation @ two

    # Then lengthen or shorten the handles for what is left to correct.
    for index, (distance, normal) in curves.items():
        q, r = points[parts[index]], result[parts[index]]
        moved = np.dot(curve_point(r, 0.5) - curve_point(q, 0.5), normal)
        first, second = unit(r[1] - r[0]), unit(r[2] - r[3])
        reach = float(np.dot(first + second, normal))
        if abs(reach) < 0.3:
            continue
        change = (distance - moved) / (0.375 * reach)
        limit = 0.12 * min(math.dist(r[0], r[1]), math.dist(r[2], r[3]))
        change = max(-limit, min(limit, change))
        result[parts[index][1]] = r[1] + first * change
        result[parts[index][2]] = r[2] + second * change

    def crossing(one, two):
        determinant = one[1][0] * two[1][1] - one[1][1] * two[1][0]
        return determinant if abs(determinant) > 0.3 else None

    # Move diagonal edges that run between two straight edges, sliding their
    # corners along those neighbours. Tiny neighbours, such as a clipped
    # corner, move along with the diagonal instead.
    count = len(parts)

    def tiny(index):
        return math.dist(*points[[parts[index][0], parts[index][-1]]]) < TINY

    for index, line in lines.items():
        for step in (-1, 1):
            other = (index + step) % count
            if other not in lines or not (tiny(other) or crossing(line, lines[other])):
                line[2] = 0
        if tiny(index):
            line[2] = 0
    for index, line in lines.items():
        after = (index + 1) % count
        if after not in lines or not (line[2] or lines[after][2]):
            continue
        other, corner = lines[after], parts[index][-1]
        if tiny(index) or tiny(after):
            moving, small = (other, index) if tiny(index) else (line, after)
            if not moving[2]:
                continue
            step = (moving[2] / moving[3][0], 0)
            result[corner] = points[corner] + step
            start, end = parts[small][0], parts[small][-1]
            if abs(points[start][1] - points[end][1]) > 0.5:
                far = start if corner == end else end
                beyond = lines.get((small + (1 if far == end else -1)) % count)
                if beyond and not beyond[2]:
                    result[far] = points[far] + step
            continue
        determinant = crossing(line, other)
        if not determinant:
            continue
        one = line[0] + (line[3] * line[2] if line[2] else 0)
        two = other[0] + (other[3] * other[2] if other[2] else 0)
        gap = two - one
        along = (gap[0] * other[1][1] - gap[1] * other[1][0]) / determinant
        result[corner] = one + line[1] * along

    # Never let a correction flip or close up an edge.
    for segment in parts * 3:
        start, end = segment[0], segment[-1]
        before, now = points[end] - points[start], result[end] - result[start]
        if np.dot(before, now) < 0.5 * np.dot(before, before):
            result[[start, end]] = points[[start, end]]
    return result


def corners(path):
    """Indexes of the points where two segments of the path meet."""
    return [i for i, node in enumerate(path.nodes) if node.type != "offcurve"]


def keep_joints(paths, uprights, moved, slope):
    """Leave corners shared by two paths uncorrected, so they stay together."""
    for one, path in enumerate(paths):
        for i in corners(path):
            x, y = uprights[one][i]
            shared = any(
                math.dist(uprights[two][j], (x, y)) <= JOINT
                for two, other in enumerate(paths)
                if two != one
                for j in corners(other)
            )
            if shared:
                moved[one][i] = (x + slope * (y - MIDDLE), y)


def slant(font, angle):
    slope = math.tan(math.radians(angle))
    masters = {master.id: master for master in font.masters}
    stems = {}
    for master in font.masters:
        stem = font.glyphs["l"].layers[master.id]
        stems[master.id] = np.ptp(points_of(stem.shapes[0])[:, 0])

    outlines = {}
    for glyph in font.glyphs:
        for key in [k for k in glyph.layers.keys() if k not in masters]:
            del glyph.layers[key]  # leftover drafts of the upright
        for layer in glyph.layers:
            outlines[glyph.name, layer.layerId] = decompose(font, layer)

    offsets, originals = {}, {}
    for glyph in font.glyphs:
        if is_upright(glyph):
            continue
        for layer in glyph.layers:
            paths = outlines[glyph.name, layer.layerId]
            if paths:
                edges = np.vstack([flatten(path) for path in paths])
            turned = any(
                isinstance(shape, GSComponent)
                and tuple(shape.transform)[:4] != (1, 0, 0, 1)
                for shape in layer.shapes
            )
            if turned:
                # A turned shape would lean the wrong way as a component.
                layer.shapes = paths
            own = [shape for shape in layer.shapes if isinstance(shape, GSPath)]
            parts = [shape for shape in layer.shapes if isinstance(shape, GSComponent)]
            uprights = [points_of(path) for path in own]
            new = [slant_path(p, edges, slope, stems[layer.layerId]) for p in own]
            keep_joints(own, uprights, new, slope)
            key = glyph.name, layer.layerId
            offsets[key] = [(part.name, *part.position) for part in parts]
            originals[key] = uprights
            for part in parts:
                x, y = part.position
                part.position = (round(x + slope * y), y)
            for path, points in zip(own, new):
                for node, (x, y) in zip(path.nodes, points):
                    node.position = (round(x), round(y))
            for anchor in layer.anchors:
                x, y = anchor.position
                # Carets are plain positions along the line.
                if not anchor.name.startswith("caret"):
                    anchor.position = (round(x + slope * (y - MIDDLE)), y)


    # A stroke added to a component follows the corners it shares with it.
    for glyph in font.glyphs:
        for layer in glyph.layers:
            key = glyph.name, layer.layerId
            own = [shape for shape in layer.shapes if isinstance(shape, GSPath)]
            for name, dx, dy in offsets.get(key, ()) if own else ():
                base = font.glyphs[name].layers[layer.layerId]
                bases = [shape for shape in base.shapes if isinstance(shape, GSPath)]
                for path, before in zip(own, originals[key]):
                    for i in corners(path):
                        for other, old in zip(bases, originals.get((name, key[1]), ())):
                            for j in corners(other):
                                if math.dist(old[j] + (dx, dy), before[i]) <= JOINT:
                                    x, y = other.nodes[j].position
                                    path.nodes[i].position = (
                                        round(x + dx + slope * dy),
                                        round(y + dy),
                                    )


def rename(font, angle):
    for master in font.masters:
        master.italicAngle = angle
        master.name += " Italic"
    for instance in font.instances:
        instance.isItalic = True
        if instance.name == "Regular":
            instance.name = "Italic"
        else:
            instance.name += " Italic"


def main():
    output = SOURCES / "GroefSans-Italic.glyphs"
    if len(sys.argv) > 1:
        output = Path(sys.argv[1])
    angle = float(sys.argv[2]) if len(sys.argv) > 2 else ANGLE
    font = glyphsLib.GSFont(str(SOURCES / "GroefSans.glyphspackage"))
    if angle:
        slant(font, angle)
        rename(font, angle)
    font.save(str(output))
    print(output)


if __name__ == "__main__":
    main()
