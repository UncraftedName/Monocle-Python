#include "decls.hpp"

namespace mon_bindings {

static mon::PortalPair ConvertPortalPairToNative(py::handle h, mon::GameVersion gv)
{
    RequireNonNull(h, MON_PARAM_NAME_CHAIN_PAIR);

    int last_placed = GetPrimType<int>(h.attr("last_placed"), MON_PARAM_NAME_CHAIN_PAIR ".last_placed");
    mon::PlacementOrder order;
    if (last_placed == 1)
        order = mon::PlacementOrder::ORANGE_OPEN_BLUE_NEW_LOCATION;
    else if (last_placed == 2)
        order = mon::PlacementOrder::BLUE_OPEN_ORANGE_NEW_LOCATION;
    else
        throw py::type_error("unexpected value for " MON_PARAM_NAME_CHAIN_PAIR ".last_placed");

    const auto blue = h.attr("blue");
    const auto orange = h.attr("orange");
    RequireNonNull(blue, MON_PARAM_NAME_CHAIN_PAIR ".blue");
    RequireNonNull(orange, MON_PARAM_NAME_CHAIN_PAIR ".orange");
    mon::Vector blue_pos = GetVec3(blue.attr("pos"), MON_PARAM_NAME_CHAIN_PAIR ".blue.pos");
    mon::Vector blue_ang = GetVec3(blue.attr("ang"), MON_PARAM_NAME_CHAIN_PAIR ".blue.ang");
    mon::Vector orange_pos = GetVec3(orange.attr("pos"), MON_PARAM_NAME_CHAIN_PAIR ".orange.pos");
    mon::Vector orange_ang = GetVec3(orange.attr("ang"), MON_PARAM_NAME_CHAIN_PAIR ".orange.ang");

    return mon::PortalPair{
        blue_pos,
        *(mon::QAngle*)&blue_ang,
        orange_pos,
        *(mon::QAngle*)&orange_ang,
        order,
        gv,
    };
}

static mon::Entity ConvertEntityToNative(py::handle h)
{
    RequireNonNull(h, MON_PARAM_NAME_CHAIN_ENT);

    const auto origin = h.attr("origin");
    const auto center = h.attr("center");
    bool is_player = GetPrimType<bool>(h.attr("is_player"), MON_PARAM_NAME_CHAIN_ENT ".is_player");

    if (is_player) {
        if (origin.is_none() == center.is_none()) {
            throw py::attribute_error("'" MON_PARAM_NAME_CHAIN_ENT
                                      "': should have either non-null origin or non-null center");
        }
        bool crouched = GetPrimType<bool>(h.attr("player_crouched"), MON_PARAM_NAME_CHAIN_ENT ".player_crouched");
        if (origin.is_none()) {
            mon::Vector pos = GetVec3(center, MON_PARAM_NAME_CHAIN_ENT ".center");
            return mon::Entity::CreatePlayerFromCenter(pos, crouched);
        } else {
            mon::Vector pos = GetVec3(origin, MON_PARAM_NAME_CHAIN_ENT ".origin");
            return mon::Entity::CreatePlayerFromOrigin(pos, crouched);
        }
    } else {
        mon::Vector pos = GetVec3(center, MON_PARAM_NAME_CHAIN_ENT ".center");
        float radius = GetPrimType<float>(h.attr("radius"), MON_PARAM_NAME_CHAIN_ENT ".radius");
        return mon::Entity::CreateBall(pos, radius);
    }

    return mon::Entity();
}

static std::pair<mon::TeleportChainParams, mon::GameVersion> ConvertParamsToNative(py::handle h)
{
    RequireNonNull(h, MON_PARAM_NAME_CHAIN_OPTS);
    mon::TeleportChainParams params;

    params.project_to_first_portal_plane =
        GetPrimType<bool>(h.attr("project_on_first_portal"), MON_PARAM_NAME_CHAIN_OPTS ".project_on_first_portal");
    params.ent_owned_by_entry_portal = GetPrimType<bool>(h.attr("entity_owned_by_entry_portal"),
                                                         MON_PARAM_NAME_CHAIN_OPTS ".entity_owned_by_entry_portal");
    params.map_origin_empty =
        GetPrimType<bool>(h.attr("map_origin_empty"), MON_PARAM_NAME_CHAIN_OPTS ".map_origin_empty");
    params.record_flags = GetPrimType<uint32_t>(h.attr("record_flags"), MON_PARAM_NAME_CHAIN_OPTS ".record_flags");
    params.n_max_teleports = GetPrimType<size_t>(h.attr("max_teleports"), MON_PARAM_NAME_CHAIN_OPTS ".max_teleports");

    int entry_color = GetPrimType<int>(h.attr("entry_portal"), MON_PARAM_NAME_CHAIN_OPTS ".entry_portal");
    if (entry_color == 1)
        params.first_tp_from_blue = true;
    else if (entry_color == 2)
        params.first_tp_from_blue = false;
    else
        throw py::value_error("unexpected value for " MON_PARAM_NAME_CHAIN_OPTS ".entry_portal");

    mon::GameVersion gv;
    int gv_val = GetPrimType<int>(h.attr("game_version"), MON_PARAM_NAME_CHAIN_OPTS ".game_version");
    if (gv_val == 5135)
        gv = mon::GV_5135;
    else if (gv_val == 9862575)
        gv = mon::GV_9862575;
    else
        throw py::value_error("unexpected value for " MON_PARAM_NAME_CHAIN_OPTS ".game_version");

    return {params, gv};
}

struct PyEntBuilder {
    py::object h_ctor_player, h_ctor_ball;

    PyEntBuilder(const py::object& h_ent_class)
        : h_ctor_player(h_ent_class.attr("create_from_player_origin")), h_ctor_ball(h_ent_class.attr("create_ball"))
    {}

    py::object Build(const mon::Entity& e)
    {
        const mon::Vector& pos = e.is_player ? e.player.origin : e.ball.center;
        py::tuple pos_tup = py::make_tuple(pos[0], pos[1], pos[2]);
        if (e.is_player)
            return h_ctor_player(pos_tup, py::arg("crouched") = e.player.crouched);
        return h_ctor_ball(pos_tup, e.ball.radius);
    }
};

static py::object ConvertResultToPython(const mon::TeleportChainParams& params, const mon::TeleportChainResult& result)
{
    auto my_mod = py::module_::import("monocle_portal");
    auto c_color = my_mod.attr("Color");
    auto c_result = my_mod.attr("ChainResult");

    PyEntBuilder entBuilder(my_mod.attr("Entity"));

    py::object p_ents;
    if (params.record_flags & mon::TCRF_RECORD_ENTITY) {
        py::tuple tup(result.ents.size());
        for (size_t i = 0; i < result.ents.size(); i++)
            tup[i] = std::move(entBuilder.Build(result.ents[i]));
        p_ents = std::move(tup);
    } else {
        p_ents = py::none();
    }

    py::object p_tp_dirs;
    if (params.record_flags & mon::TCRF_RECORD_TP_DIRS) {
        py::tuple tup(result.tp_dirs.size());
        for (size_t i = 0; i < result.tp_dirs.size(); i++)
            tup[i] = c_color(result.tp_dirs[i] == params.first_tp_from_blue ? 1 : 2);
        p_tp_dirs = std::move(tup);
    } else {
        p_tp_dirs = py::none();
    }

    return c_result(py::arg("max_teleports_exceeded") = result.max_tps_exceeded,
                    py::arg("total_teleports") = result.total_n_teleports,
                    py::arg("cumulative_teleports") = result.cum_teleports,
                    py::arg("final_entity") = std::move(entBuilder.Build(result.ent)),
                    py::arg("entities") = std::move(p_ents),
                    py::arg("teleport_directions") = std::move(p_tp_dirs));
}

py::object GenerateChain(const py::object& portal_pair, const py::object& entity, const py::object& options)
{
    auto [params, gv] = ConvertParamsToNative(options);
    mon::PortalPair pp = ConvertPortalPairToNative(portal_pair, gv);
    params.ent = ConvertEntityToNative(entity);
    params.pp = &pp;

    mon::TeleportChainResult result;
    mon::GenerateTeleportChain(params, result);

    return ConvertResultToPython(params, result);
}

} // namespace mon_bindings
