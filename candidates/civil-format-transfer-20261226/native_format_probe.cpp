// Independent diagnostic harness; calls the actual pinned native function.
// Compile with -I/path/to/lab/tools/lab-native/programs and include dirs.
#define main embedded_eval_panel_main
#include "eval_panel.cpp"
#undef main
int main(int argc, char** argv) {
    if (argc > 1) return embedded_eval_panel_main(argc, argv);
    try {
        for (std::string line; std::getline(std::cin, line);) {
            const auto v = js::parse(line);
            PanelRow r;
            r.id = str(v, "id");
            r.format_mode = str(v, "mode");
            for (auto [name, dst] : {std::pair{"aliases", &r.format_aliases},
                                    std::pair{"foil", &r.format_foil}, std::pair{"other", &r.format_other}}) {
                const auto* a = v.find(name);
                if (!a || !a->is(js::Value::Kind::array)) throw std::runtime_error("class array");
                for (const auto& x : a->items) {
                    if (!x.is(js::Value::Kind::string)) throw std::runtime_error("class string");
                    dst->push_back(x.text);
                }
            }
            const auto f = read_format(r, str(v, "raw"));
            std::cout << js::dump(js::object({{"id", js::string(r.id)},
                {"observed", js::string(f.observed)}, {"content", js::string(f.content)},
                {"strict", boolean(f.strict)}, {"alternate_correct", boolean(f.alternate)}})) << '\n';
        }
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n'; return 1;
    }
}
