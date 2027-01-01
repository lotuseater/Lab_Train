#include "labnn/vision_causal_order_teacher.h"
#include "labnn/vision_scene_rows.h"

#include <iostream>
#include <numeric>
#include <stdexcept>

namespace teacher = labnn::vision_causal_order_teacher;
namespace named = labnn::vision_named_geometry;

int main(int argc, char** argv) try {
    if (argc != 2) throw std::invalid_argument("usage: native HELD_JSONL");
    labnn::vision_scene_rows::SceneRows rows(argv[1]);
    if (rows.size() != 2048 || rows.dropped() || rows.removed_slots())
        throw std::runtime_error("unexpected row count or dropped scene slots");
    size_t witnesses = 0, inferred = 0;
    for (size_t i = 0; i < rows.size(); ++i) {
        const auto row = rows.at(i, labnn::vision_scene_rows::Arm::oracle, [](const std::string&) {
            return std::vector<float>(4, 0.f);
        });
        if (row.kind != teacher::kind || row.slots() != 2 * rows.raw(i).at("entity_count").get<size_t>()
            || row.letters.size() != 3)
            throw std::runtime_error("bad scene row");
        std::vector<size_t> ends(row.prompt.size());
        std::iota(ends.begin(), ends.end(), size_t{1});
        auto plan = named::prompt_plan(row.prompt, ends);
        const auto before = plan.premises.size();
        teacher::qualify_and_append(row.prompt, row.answer, plan);
        inferred += plan.premises.size() - before;
        witnesses += plan.witness.has_value();
    }
    if (witnesses != 640 || inferred != 1024)
        throw std::runtime_error("wrong witness or transitive qualification counts");
    std::cout << "{\"rows\":" << rows.size() << ",\"dropped\":" << rows.dropped()
              << ",\"removed_slots\":" << rows.removed_slots() << ",\"unknown_witnesses\":" << witnesses
              << ",\"implied_relations\":" << inferred << "}\n";
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
