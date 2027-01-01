// CPU filter for point-conditioned, grid-decoded binary masks.
// stdin: raw bytes then interleaved RGB8. stdout: one JSON line then mask bytes.
#include <algorithm>
#include <charconv>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <string_view>
#include <vector>

namespace {
using Bytes = std::vector<std::uint8_t>;

struct Frame {
    int width, height, grid, anchor;
    Bytes raw, rgb;

    // Mean RGB step along a three-pixel tangent, with signed channel
    // differences so opposing noise on adjacent scanlines cancels.
    double edge(int i, int stride, int tangent) const {
        int strength = 0;
        for (int c = 0; c < 3; ++c) {
            int sum = 0;
            for (int k : {-1, 0, 1}) {
                int j = 3 * (i + k * tangent) + c;
                sum += int(rgb[j]) - int(rgb[j - 3 * stride]);
            }
            strength += std::abs(sum);
        }
        return strength / 9.0;
    }

    // Move an existing transition only toward an isolated peak that
    // dominates both the current edge and the surrounding texture.
    void scan(Bytes& candidate, int length, int lines, int stride, int tangent, int radius) const {
        if (!radius) return;
        // Store one signed shift per transition. A second pass checks
        // agreement along the boundary before changing any pixels.
        std::vector<std::int8_t> shifts(raw.size());
        for (int y = 1; y + 1 < lines; ++y) {
            for (int x = radius + 1; x + radius < length; ++x) {
                const int i = x * stride + y * tangent;
                if (raw[i] == raw[i - stride]) continue;
                if (raw[i - tangent] != raw[i] || raw[i + tangent] != raw[i] ||
                    raw[i - stride - tangent] != raw[i - stride] ||
                    raw[i - stride + tangent] != raw[i - stride]) continue;
                bool isolated = true;
                for (int k = 1; k <= radius; ++k)
                    if (raw[i + k * stride] != raw[i] ||
                        raw[i - (k + 1) * stride] != raw[i - stride]) isolated = false;
                if (!isolated) continue;

                double peak = 0, second = 0, total = 0;
                int shift = 0;
                for (int k = -radius; k <= radius; ++k) {
                    double g = edge(i + k * stride, stride, tangent);
                    total += g;
                    if (g > peak) {
                        second = peak;
                        peak = g;
                        shift = k;
                    } else second = std::max(second, g);
                }
                const double noise = (total - peak) / (2 * radius);
                if (!shift || peak < 18 + 2 * noise || peak - second < 6 + .2 * peak) continue;
                // Require independent support on the actual scanline too.
                int j = i + shift * stride;
                int contrast = 0;
                for (int c = 0; c < 3; ++c)
                    contrast += std::abs(int(rgb[3*j+c]) - int(rgb[3*(j-stride)+c]));
                if (contrast < 1.5 * peak) continue;
                shifts[i] = static_cast<std::int8_t>(shift);
            }
        }
        for (int y = 1; y + 1 < lines; ++y) {
            for (int x = radius + 1; x + radius < length; ++x) {
                const int i = x * stride + y * tangent;
                const int shift = shifts[i];
                auto agrees = [&](int s) {
                    return s * shift > 0 && std::abs(s - shift) <= 1;
                };
                if (!shift || !agrees(shifts[i - tangent]) || !agrees(shifts[i + tangent])) continue;
                for (int k = std::min(shift, 0); k < std::max(shift, 0); ++k) {
                    int p = i + k * stride;
                    candidate[p] = 1 - raw[p];
                }
            }
        }
    }

    Bytes connected(const Bytes& mask) const {
        Bytes seen(mask.size());
        std::vector<int> queue{anchor};
        seen[anchor] = 1;
        auto visit = [&](int p) {
            if (mask[p] && !seen[p]) {
                seen[p] = 1;
                queue.push_back(p);
            }
        };
        for (std::size_t k = 0; k < queue.size(); ++k) {
            int i = queue[k];
            if (i % width) visit(i - 1);
            if (i % width + 1 < width) visit(i + 1);
            if (i >= width) visit(i - width);
            if (i + width < int(mask.size())) visit(i + width);
        }
        return seen;
    }

    int perimeter(const Bytes& mask) const {
        int p = 0;
        for (int i = 0; i < int(mask.size()); ++i) {
            if (!mask[i]) continue;
            p += (i % width == 0 || !mask[i-1]) + (i % width == width-1 || !mask[i+1])
               + (i < width || !mask[i-width]) + (i + width >= int(mask.size()) || !mask[i+width]);
        }
        return p;
    }

    void refine() const {
        int rx = 0, ry = 0, budget = 0, changed = 0;
        auto emit = [&](const char* reason, const Bytes& out) {
            std::cout << "{\"reason\":\"" << reason << "\",\"rx\":" << rx << ",\"ry\":" << ry
                      << ",\"budget\":" << budget << ",\"proposed\":" << changed << "}\n";
            std::cout.write(reinterpret_cast<const char*>(out.data()), out.size());
        };
        if (!raw[anchor]) return emit("raw_anchor_miss", raw);
        const int area = std::accumulate(raw.begin(), raw.end(), 0);
        const int p = perimeter(raw);
        const double scale = 2.0 * area / p; // half side for a square
        auto radius = [&](int side) {
            return int(std::min({8.0, .20 * scale, .50 * side / grid}));
        };
        rx = radius(width);
        ry = radius(height);
        budget = int(std::min(.08 * area, .18 * p * (rx + ry) / 2));
        if (!budget || !(rx || ry)) return emit("insufficient_scale", raw);
        Bytes candidate = raw;
        scan(candidate, width, height, 1, width, rx);
        scan(candidate, height, width, width, 1, ry);
        for (int i = 0; i < int(raw.size()); ++i) changed += raw[i] != candidate[i];
        if (!candidate[anchor]) return emit("anchor_veto", raw);
        if (!changed) return emit("no_supported_shift", raw);
        if (changed > budget) return emit("change_budget", raw);
        if (perimeter(candidate) > 1.10 * p) return emit("fragmentation", raw);
        const auto before = connected(raw), after = connected(candidate);
        for (int i = 0; i < int(raw.size()); ++i) {
            // Unrelated components must be identical, including membership.
            if ((raw[i] && !before[i]) != (candidate[i] && !after[i]))
                return emit("component_veto", raw);
        }
        emit("applied", candidate);
    }
};

int integer(std::string_view s) {
    int n = 0;
    auto [end, ec] = std::from_chars(s.data(), s.data() + s.size(), n);
    if (ec != std::errc{} || end != s.data() + s.size()) throw std::invalid_argument("integer");
    return n;
}
} // namespace

int main(int argc, char** argv) try {
    if (argc != 5) throw std::invalid_argument("expected width height grid anchorIndex");
    const int w = integer(argv[1]), h = integer(argv[2]), grid = integer(argv[3]), a = integer(argv[4]);
    if (w <= 0 || h <= 0 || 1LL*w*h > 16777216 || a < 0 || a >= w*h ||
        (grid != 24 && grid != 48 && grid != 64)) throw std::invalid_argument("frame or anchor");
    Frame frame{w, h, grid, a, Bytes(w*h), Bytes(3*w*h)};
    for (auto* b : {&frame.raw, &frame.rgb})
        if (!std::cin.read(reinterpret_cast<char*>(b->data()), b->size()))
            throw std::invalid_argument("short input");
    if (std::cin.peek() != EOF || std::ranges::max(frame.raw) > 1)
        throw std::invalid_argument("invalid input");
    frame.refine();
    return !std::cout;
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 2;
}
