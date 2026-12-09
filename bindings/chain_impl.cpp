#include "config.hpp"
#include "utils.hpp"

#include <pybind11/numpy.h>

namespace mpc {

class EntBuilder {
    EntBuilder(EntBuilder&) = delete;
    EntBuilder(EntBuilder&&) = delete;

    inline static std::unique_ptr<EntBuilder> inst;

    // python-side classes for player & ball
    py::object c_player;
    py::object c_ball;

    EntBuilder()
    {
        auto my_mod = py::module_::import(MON_PACKAGE_NAME);
        c_player = my_mod.attr(MON_PY_ENT_PLAYER_CLASS);
        c_ball = my_mod.attr(MON_PY_ENT_BALL_CLASS);
        // release handles to python classes on unload
        mpc::RegisterShutdown([] { inst.reset(); });
    }

public:
    static EntBuilder& Singleton()
    {
        if (!inst)
            inst = std::unique_ptr<EntBuilder>(new EntBuilder{});
        return *inst;
    }

    mon::Entity EntToNative(py::handle h)
    {
        if (py::isinstance(h, c_player)) {
            return mon::Entity::CreatePlayerFromOrigin(
                GetVec3(h.attr("origin"), MON_PY_ENT_PLAYER_CLASS ".origin"),
                GetPrimType<bool>(h.attr("crouched"), MON_PY_ENT_PLAYER_CLASS ".crouched"));
        } else if (py::isinstance(h, c_ball)) {
            float radius = GetPrimType<float>(h.attr("radius"), MON_PY_ENT_BALL_CLASS ".radius");
            if (radius < 1.f) // same assert used in ShouldTeleport to account for portal hole dimensions
                throw py::value_error(MON_PY_ENT_BALL_CLASS ".radius must be at least 1");
            return mon::Entity::CreateBall(GetVec3(h.attr("center"), MON_PY_ENT_BALL_CLASS ".center"),
                                           radius);
        } else {
            throw py::type_error("'" MON_PARAM_NAME_CHAIN_ENT "' is not an instance of " MON_PY_ENT_PLAYER_CLASS
                                 " or " MON_PY_ENT_BALL_CLASS);
        }
    }

    py::object EntToPy(const mon::Entity& e)
    {
        const mon::Vector& pos = e.is_player ? e.player.origin : e.ball.center;
        py::array_t<float> npa(3, (const float*)&pos);
        if (e.is_player)
            return c_player(npa, py::arg("crouched") = e.player.crouched);
        return c_ball(npa, e.ball.radius);
    }
};

static mon::PortalPair ConvertPortalPairToNative(py::handle h, mon::GameVersion gv)
{
    RequireNonNull(h, MON_PARAM_NAME_CHAIN_PAIR);

    int last_placed = GetPrimType<int>(h.attr("last_placed"), MON_PARAM_NAME_CHAIN_PAIR ".last_placed");
    mon::PlacementOrder order;
    if (last_placed == MON_BLUE_PORTAL)
        order = mon::PlacementOrder::ORANGE_OPEN_BLUE_NEW_LOCATION;
    else if (last_placed == MON_ORANGE_PORTAL)
        order = mon::PlacementOrder::BLUE_OPEN_ORANGE_NEW_LOCATION;
    else
        throw py::value_error("unexpected value for " MON_PARAM_NAME_CHAIN_PAIR ".last_placed");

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

static std::pair<mon::TeleportChainParams, mon::GameVersion> ConvertParamsToNative(py::handle h)
{
    RequireNonNull(h, MON_PARAM_NAME_CHAIN_OPTS);
    mon::TeleportChainParams params;

    params.project_to_first_portal_plane =
        GetPrimType<bool>(h.attr("project_to_first_portal"), MON_PARAM_NAME_CHAIN_OPTS ".project_to_first_portal");
    params.ent_owned_by_entry_portal = GetPrimType<bool>(h.attr("entity_owned_by_entry_portal"),
                                                         MON_PARAM_NAME_CHAIN_OPTS ".entity_owned_by_entry_portal");
    params.map_origin_empty =
        GetPrimType<bool>(h.attr("map_origin_empty"), MON_PARAM_NAME_CHAIN_OPTS ".map_origin_empty");
    params.record_flags = GetPrimType<uint32_t>(h.attr("record_flags"), MON_PARAM_NAME_CHAIN_OPTS ".record_flags");
    params.n_max_teleports = GetPrimType<size_t>(h.attr("max_teleports"), MON_PARAM_NAME_CHAIN_OPTS ".max_teleports");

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

static bool GetEntryPortalFromParam(py::handle h)
{
    int entry_color = GetPrimType<int>(h, MON_PARAM_NAME_CHAIN_ENTRY_PORTAL);
    if (entry_color == MON_BLUE_PORTAL)
        return true;
    else if (entry_color == MON_ORANGE_PORTAL)
        return false;
    else
        throw py::value_error("unexpected value for " MON_PARAM_NAME_CHAIN_ENTRY_PORTAL);
}

static py::object ConvertResultToPython(const mon::TeleportChainParams& params, const mon::TeleportChainResult& result)
{
    auto my_mod = py::module_::import(MON_PACKAGE_NAME);
    auto c_color = my_mod.attr("Color");
    auto c_result = my_mod.attr("ChainResult");

    auto& ent_builder = EntBuilder::Singleton();

    py::object p_ents;
    if (params.record_flags & mon::TCRF_RECORD_ENTITY) {
        py::tuple tup(result.ents.size());
        for (size_t i = 0; i < result.ents.size(); i++)
            tup[i] = std::move(ent_builder.EntToPy(result.ents[i]));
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
                    py::arg("final_entity") = std::move(ent_builder.EntToPy(result.ent)),
                    py::arg("entities") = std::move(p_ents),
                    py::arg("teleport_directions") = std::move(p_tp_dirs));
}

py::object GenerateChain(const py::object& portal_pair,
                         const py::object& entity,
                         const py::object& entry_portal,
                         const py::object& options)
{
    auto [params, gv] = ConvertParamsToNative(options);
    params.first_tp_from_blue = GetEntryPortalFromParam(entry_portal);
    mon::PortalPair pp = ConvertPortalPairToNative(portal_pair, gv);
    params.ent = EntBuilder::Singleton().EntToNative(entity);
    params.pp = &pp;

    mon::TeleportChainResult result;
    mon::GenerateTeleportChain(params, result);

    return ConvertResultToPython(params, result);
}

} // namespace mpc
