#include "config.hpp"
#include "utils.hpp"

#include <pybind11/numpy.h>

namespace mpc {

// helper class for converting some between python/native classes
class ConversionHelper {
    ConversionHelper(ConversionHelper&) = delete;
    ConversionHelper(ConversionHelper&&) = delete;

    inline static std::unique_ptr<ConversionHelper> inst;

    // python-side classes for player & ball
    py::object c_player;
    py::object c_ball;
    // python-side class for point-to-plane dist
    py::object c_point_plane_dist;

    ConversionHelper()
    {
        auto my_mod = py::module_::import(MPC_MODULE_NAME);
        c_player = my_mod.attr(MPC_PY_ENT_PLAYER_CLASS);
        c_ball = my_mod.attr(MPC_PY_ENT_BALL_CLASS);
        c_point_plane_dist = my_mod.attr(MPC_PY_PLANE_DIFF_CLASS);
        // release handles to python classes on unload
        mpc::RegisterShutdown([] { inst.reset(); });
    }

public:
    static ConversionHelper& Singleton()
    {
        if (!inst)
            inst = std::unique_ptr<ConversionHelper>(new ConversionHelper{});
        return *inst;
    }

    mon::Entity EntToNative(py::handle h)
    {
        if (py::isinstance(h, c_player)) {
            return mon::Entity::CreatePlayerFromOrigin(
                GetVec3(h.attr("origin"), MPC_PY_ENT_PLAYER_CLASS ".origin"),
                GetPrimType<bool>(h.attr("crouched"), MPC_PY_ENT_PLAYER_CLASS ".crouched"));
        } else if (py::isinstance(h, c_ball)) {
            float radius = GetPrimType<float>(h.attr("radius"), MPC_PY_ENT_BALL_CLASS ".radius");
            if (radius < 1.f) // same assert used in ShouldTeleport to account for portal hole dimensions
                throw py::value_error(MPC_PY_ENT_BALL_CLASS ".radius must be at least 1");
            return mon::Entity::CreateBall(GetVec3(h.attr("center"), MPC_PY_ENT_BALL_CLASS ".center"), radius);
        } else {
            throw py::type_error("'" MPC_PARAM_NAME_ENT "' is not an instance of " MPC_PY_ENT_PLAYER_CLASS
                                 " or " MPC_PY_ENT_BALL_CLASS);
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

    py::object PointPlaneDistToPy(const mon::PointToPortalPlaneUlpDist& d)
    {
        if (!d.is_valid)
            return py::none();
        return c_point_plane_dist(py::arg("n_ulps") = d.n_ulps,
                                  py::arg("axis") = d.ax,
                                  py::arg("point_was_behind_portal") = d.pt_was_behind_portal);
    }
};

static mon::PortalPair ConvertPortalPairToNative(py::handle h, mon::GameVersion gv)
{
    RequireNonNull(h, MPC_PARAM_NAME_PORTAL_PAIR);

    int last_placed = GetPrimType<int>(h.attr("last_placed"), MPC_PARAM_NAME_PORTAL_PAIR ".last_placed");
    mon::PlacementOrder order;
    if (last_placed == MPC_BLUE_PORTAL)
        order = mon::PlacementOrder::ORANGE_OPEN_BLUE_NEW_LOCATION;
    else if (last_placed == MPC_ORANGE_PORTAL)
        order = mon::PlacementOrder::BLUE_OPEN_ORANGE_NEW_LOCATION;
    else
        throw py::value_error("unexpected value for " MPC_PARAM_NAME_PORTAL_PAIR ".last_placed");

    const auto blue = h.attr("blue");
    const auto orange = h.attr("orange");
    RequireNonNull(blue, MPC_PARAM_NAME_PORTAL_PAIR ".blue");
    RequireNonNull(orange, MPC_PARAM_NAME_PORTAL_PAIR ".orange");
    mon::Vector blue_pos = GetVec3(blue.attr("pos"), MPC_PARAM_NAME_PORTAL_PAIR ".blue.pos");
    mon::Vector blue_ang = GetVec3(blue.attr("ang"), MPC_PARAM_NAME_PORTAL_PAIR ".blue.ang");
    mon::Vector orange_pos = GetVec3(orange.attr("pos"), MPC_PARAM_NAME_PORTAL_PAIR ".orange.pos");
    mon::Vector orange_ang = GetVec3(orange.attr("ang"), MPC_PARAM_NAME_PORTAL_PAIR ".orange.ang");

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
    RequireNonNull(h, MPC_PARAM_NAME_OPTS);
    mon::TeleportChainParams params;

    params.project_to_first_portal_plane =
        GetPrimType<bool>(h.attr("project_to_first_portal"), MPC_PARAM_NAME_OPTS ".project_to_first_portal");
    params.ent_owned_by_entry_portal =
        GetPrimType<bool>(h.attr("entity_owned_by_entry_portal"), MPC_PARAM_NAME_OPTS ".entity_owned_by_entry_portal");
    params.map_origin_empty = GetPrimType<bool>(h.attr("map_origin_empty"), MPC_PARAM_NAME_OPTS ".map_origin_empty");
    params.record_flags = GetPrimType<uint32_t>(h.attr("record_flags"), MPC_PARAM_NAME_OPTS ".record_flags");
    params.n_max_teleports = GetPrimType<size_t>(h.attr("max_teleports"), MPC_PARAM_NAME_OPTS ".max_teleports");

    mon::GameVersion gv;
    int gv_val = GetPrimType<int>(h.attr("game_version"), MPC_PARAM_NAME_OPTS ".game_version");
    if (gv_val == 5135)
        gv = mon::GV_5135;
    else if (gv_val == 9862575)
        gv = mon::GV_9862575;
    else
        throw py::value_error("unexpected value for " MPC_PARAM_NAME_OPTS ".game_version");

    return {params, gv};
}

static bool GetEntryPortalFromParam(py::handle h)
{
    int entry_color = GetPrimType<int>(h, MPC_PARAM_NAME_ENTRY_PORTAL);
    if (entry_color == MPC_BLUE_PORTAL)
        return true;
    else if (entry_color == MPC_ORANGE_PORTAL)
        return false;
    else
        throw py::value_error("unexpected value for " MPC_PARAM_NAME_ENTRY_PORTAL);
}

static py::object ConvertResultToPython(const mon::TeleportChainParams& params,
                                        const mon::TeleportChainResult& result,
                                        uint32_t orig_record_flags,
                                        uint32_t custom_record_flags)
{
    auto my_mod = py::module_::import(MPC_MODULE_NAME);
    auto c_color = my_mod.attr("Color");
    auto c_result = my_mod.attr("ChainResult");

    auto& convertHelper = ConversionHelper::Singleton();

    // for the returned lists, only create the objects if the user specified it (orig_record_flags)

    py::object p_ents;
    if (orig_record_flags & mon::TCRF_RECORD_ENTITY) {
        py::tuple tup(result.ents.size());
        for (size_t i = 0; i < result.ents.size(); i++)
            tup[i] = std::move(convertHelper.EntToPy(result.ents[i]));
        p_ents = std::move(tup);
    } else {
        p_ents = py::none();
    }

    py::object p_tp_dirs;
    if (orig_record_flags & mon::TCRF_RECORD_TP_DIRS) {
        py::tuple tup(result.tp_dirs.size());
        for (size_t i = 0; i < result.tp_dirs.size(); i++)
            tup[i] = c_color(result.tp_dirs[i] == params.first_tp_from_blue ? MPC_BLUE_PORTAL : MPC_ORANGE_PORTAL);
        p_tp_dirs = std::move(tup);
    } else {
        p_tp_dirs = py::none();
    }

    py::object p_plane_diffs;
    if (orig_record_flags & mon::TCRF_RECORD_PLANE_DIFFS) {
        py::tuple tup(result.portal_plane_diffs.size());
        for (size_t i = 0; i < result.portal_plane_diffs.size(); i++)
            tup[i] = convertHelper.PointPlaneDistToPy(result.portal_plane_diffs[i]);
        p_plane_diffs = std::move(tup);
    } else {
        p_plane_diffs = py::none();
    }

    // for all of the dumps, write them to this string stream and reuse it
    std::ostringstream os;

    py::object dump_mini;
    if (custom_record_flags & MPC_CUSTOM_RECORD_FLAG_MINI) {
        result.MiniDump(os, params);
        dump_mini = py::str(os.str());
        os.str("");
        os.clear();
    } else {
        dump_mini = py::none();
    }

    py::object dump_flowchart;
    if (custom_record_flags & MPC_CUSTOM_RECORD_FLAG_FLOWCHART) {
        os << result.graphviz_flow_control;
        dump_flowchart = py::str(os.str());
        os.str("");
        os.clear();
    } else {
        dump_flowchart = py::none();
    }

    py::object dump_precision_csv;
    if (custom_record_flags & MPC_CUSTOM_RECORD_FLAG_PRECISION_CSV) {
        result.CompareWithHighPrecisionChainToCsv(os, params);
        dump_precision_csv = py::str(os.str());
        os.str("");
        os.clear();
    } else {
        dump_precision_csv = py::none();
    }

    return c_result(py::arg("max_teleports_exceeded") = result.max_tps_exceeded,
                    py::arg("total_teleports") = result.total_n_teleports,
                    py::arg("cumulative_teleports") = result.cum_teleports,
                    py::arg("final_entity") = std::move(convertHelper.EntToPy(result.ent)),
                    py::arg("entities") = std::move(p_ents),
                    py::arg("portal_plane_diffs") = std::move(p_plane_diffs),
                    py::arg("teleport_directions") = std::move(p_tp_dirs),
                    py::arg("mini_dump") = dump_mini,
                    py::arg("flowchart_dump") = dump_flowchart,
                    py::arg("precision_dump") = dump_precision_csv);
}

py::object GenerateChain(const py::object& portal_pair,
                         const py::object& entity,
                         const py::object& options,
                         const py::object& entry_portal,
                         const py::object& custom_record_flags)
{
    auto [params, gv] = ConvertParamsToNative(options);
    params.first_tp_from_blue = GetEntryPortalFromParam(entry_portal);
    mon::PortalPair pp = ConvertPortalPairToNative(portal_pair, gv);
    params.ent = ConversionHelper::Singleton().EntToNative(entity);
    params.pp = &pp;

    /*
    * The API I set up in monocle for the all the custom dumps is pretty gross
    * and botched. I'd like the python bindings to hide at least a little bit
    * of that grossness, and that (partially) goes here. All of the dumps
    * require certain record flags to be set when generating the chain; I'll
    * set those for the user here. BUT to not return the python objects if the
    * user didn't request them, I'll pass the orignal param flags to the
    * function which makes the python result.
    */

    uint32_t custom_flags = GetPrimType<uint32_t>(custom_record_flags, MPC_PARAM_NAME_CUSTOM_RECORD_FLAGS);
    uint32_t orig_record_flags = params.record_flags;

    if (custom_flags & MPC_CUSTOM_RECORD_FLAG_MINI)
        params.record_flags |= mon::TCRF_RECORD_ENTITY | mon::TCRF_RECORD_TP_DIRS;
    if (custom_flags & MPC_CUSTOM_RECORD_FLAG_FLOWCHART)
        params.record_flags |= mon::TCRF_RECORD_GRAPHVIZ_FLOW_CONTROL | mon::TCRF_RECORD_PLANE_DIFFS;
    if (custom_flags & MPC_CUSTOM_RECORD_FLAG_PRECISION_CSV)
        params.record_flags |= mon::TCRF_RECORD_ENTITY | mon::TCRF_RECORD_TP_DIRS;

    mon::TeleportChainResult result;
    mon::GenerateTeleportChain(params, result);

    return ConvertResultToPython(params, result, orig_record_flags, custom_flags);
}

} // namespace mpc
