#include "stdafx.h"
#include "DataSolveLib.h"

#include <cerrno>
#include <cstdlib>
#include <fstream>
#include <iconv.h>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

namespace {

bool IsValidUtf8(const std::string& input)
{
    std::size_t i = 0;
    while (i < input.size())
    {
        unsigned char ch = static_cast<unsigned char>(input[i]);
        if (ch <= 0x7F)
        {
            ++i;
            continue;
        }

        std::size_t length = 0;
        if ((ch & 0xE0) == 0xC0)
        {
            if (ch < 0xC2)
            {
                return false;
            }
            length = 2;
        }
        else if ((ch & 0xF0) == 0xE0)
        {
            length = 3;
        }
        else if ((ch & 0xF8) == 0xF0)
        {
            if (ch > 0xF4)
            {
                return false;
            }
            length = 4;
        }
        else
        {
            return false;
        }

        if (i + length > input.size())
        {
            return false;
        }
        for (std::size_t j = 1; j < length; ++j)
        {
            if ((static_cast<unsigned char>(input[i + j]) & 0xC0) != 0x80)
            {
                return false;
            }
        }

        if (length == 3)
        {
            unsigned char ch1 = static_cast<unsigned char>(input[i + 1]);
            if (ch == 0xE0 && ch1 < 0xA0)
            {
                return false;
            }
            if (ch == 0xED && ch1 >= 0xA0)
            {
                return false;
            }
        }
        else if (length == 4)
        {
            unsigned char ch1 = static_cast<unsigned char>(input[i + 1]);
            if (ch == 0xF0 && ch1 < 0x90)
            {
                return false;
            }
            if (ch == 0xF4 && ch1 >= 0x90)
            {
                return false;
            }
        }

        i += length;
    }
    return true;
}

std::string ConvertEncoding(const std::string& input, const char* from_encoding)
{
    iconv_t converter = iconv_open("UTF-8", from_encoding);
    if (converter == reinterpret_cast<iconv_t>(-1))
    {
        return {};
    }

    std::size_t in_left = input.size();
    std::size_t out_left = input.size() * 4 + 32;
    std::string output(out_left, '\0');

    char* in_buf = const_cast<char*>(input.data());
    char* out_buf = output.data();
    while (in_left > 0)
    {
        std::size_t ret = iconv(converter, &in_buf, &in_left, &out_buf, &out_left);
        if (ret != static_cast<std::size_t>(-1))
        {
            continue;
        }

        if (errno == E2BIG)
        {
            std::size_t used = output.size() - out_left;
            output.resize(output.size() * 2);
            out_buf = output.data() + used;
            out_left = output.size() - used;
            continue;
        }

        iconv_close(converter);
        return {};
    }

    iconv_close(converter);
    output.resize(output.size() - out_left);
    return output;
}

std::string NormalizeText(const char* s, bool* used_binary_escape = nullptr)
{
    if (used_binary_escape != nullptr)
    {
        *used_binary_escape = false;
    }
    if (s == nullptr)
    {
        return {};
    }

    std::string raw(s);
    if (raw.empty() || IsValidUtf8(raw))
    {
        return raw;
    }

    std::string converted = ConvertEncoding(raw, "GB18030");
    if (!converted.empty() && IsValidUtf8(converted))
    {
        return converted;
    }

    if (used_binary_escape != nullptr)
    {
        *used_binary_escape = true;
    }
    return raw;
}

std::string JsonEscape(const char* s)
{
    bool binary_escape = false;
    std::string text = NormalizeText(s, &binary_escape);
    std::ostringstream out;
    out << '"';
    if (!text.empty())
    {
        for (const unsigned char* p = reinterpret_cast<const unsigned char*>(text.data());
             p != reinterpret_cast<const unsigned char*>(text.data() + text.size());
             ++p)
        {
            switch (*p)
            {
            case '\\': out << "\\\\"; break;
            case '"': out << "\\\""; break;
            case '\b': out << "\\b"; break;
            case '\f': out << "\\f"; break;
            case '\n': out << "\\n"; break;
            case '\r': out << "\\r"; break;
            case '\t': out << "\\t"; break;
            default:
                if (*p < 0x20 || (binary_escape && *p >= 0x80))
                {
                    char buf[8];
                    std::snprintf(buf, sizeof(buf), "\\u%04x", *p);
                    out << buf;
                }
                else
                {
                    out << static_cast<char>(*p);
                }
            }
        }
    }
    out << '"';
    return out.str();
}

int RunAnalysis(const std::string& workdir, const std::string& tpb, const std::string& output_json)
{
    AlgInit(const_cast<char*>(workdir.c_str()), static_cast<int>(workdir.size()));

    File4Nodejs file_info{};
    int32_t set_file_ret = SetFile(const_cast<char*>(tpb.c_str()), static_cast<int32_t>(tpb.size()), &file_info);
    if (set_file_ret <= 0)
    {
        std::cerr << "SetFile failed: " << set_file_ret << "\n";
        return 2;
    }

    int channel_offset[CH_N] = { 0 };
    SetChannelOffset(channel_offset, CH_N);

    uint8_t begin_ret = BeginAnalyse(0, nullptr, 0);
    if (begin_ret == 0)
    {
        std::cerr << "BeginAnalyse failed\n";
        return 3;
    }

    uint32_t current_use = 0;
    uint32_t current_count = 0;
    uint32_t wound_count = 0;
    uint8_t is_finish = 0;
    while (is_finish == 0)
    {
        GetAnalyseProcess(&current_use, &current_count, &wound_count, &is_finish);
        Sleep(10);
    }

    FileSolveInfo solve_info{};
    GetSolveInfoItemCount(&solve_info);

    std::vector<BackAction> backs(solve_info.BackCount);
    std::vector<BLOCK_B4Nodejs> blocks(solve_info.BlockCount);
    std::vector<Position_Mark_RAW> marks(solve_info.MarkCount);
    std::vector<Wound4Nodejs> wounds(solve_info.WoundCount);
    std::vector<Position_Mark_RAW> manual_marks(solve_info.QualityInfo.ManualMarkCount);
    std::vector<LoseCouple> lose_couples(solve_info.QualityInfo.LoseCoupleCount);
    std::vector<ErroeRect> error_rects(solve_info.QualityInfo.ErroeRectCount);
    std::vector<LoseDetect> lose_detects(solve_info.QualityInfo.LoseDetectCount);

    solve_info.Backs = backs.data();
    solve_info.Blocks = blocks.data();
    solve_info.Marks = marks.data();
    solve_info.Wounds = wounds.data();
    solve_info.QualityInfo.ManualMarKs = manual_marks.data();
    solve_info.QualityInfo.LoseCouples = lose_couples.data();
    solve_info.QualityInfo.ErroeRects = error_rects.data();
    solve_info.QualityInfo.LoseDetects = lose_detects.data();
    GetSolveInfo(&solve_info);

    std::ofstream out(output_json);
    if (!out)
    {
        std::cerr << "Failed to open output json: " << output_json << "\n";
        return 4;
    }

    out << "{\n";
    out << "  \"tpb\": " << JsonEscape(tpb.c_str()) << ",\n";
    out << "  \"wound_count\": " << solve_info.WoundCount << ",\n";
    out << "  \"wounds\": [\n";
    for (int i = 0; i < solve_info.WoundCount; ++i)
    {
        const Wound4Nodejs& w = wounds[i];
        out << "    {\n";
        out << "      \"indexL\": " << w.Step2 << ",\n";
        out << "      \"block\": " << w.Block << ",\n";
        out << "      \"step\": " << w.Step << ",\n";
        out << "      \"step2\": " << w.Step2 << ",\n";
        out << "      \"step_left\": " << w.StepLeft << ",\n";
        out << "      \"row1\": " << static_cast<int>(w.Row1) << ",\n";
        out << "      \"row2\": " << static_cast<int>(w.Row2) << ",\n";
        out << "      \"x_size\": " << w.XSize << ",\n";
        out << "      \"y_size\": " << w.YSize << ",\n";
        out << "      \"place\": " << w.Place << ",\n";
        out << "      \"type\": " << w.Type << ",\n";
        out << "      \"degree\": " << w.Degree << ",\n";
        out << "      \"walk\": " << w.Walk << ",\n";
        out << "      \"walk2\": " << w.Walk2 << ",\n";
        out << "      \"lat\": " << w.Lat << ",\n";
        out << "      \"log\": " << w.Log << ",\n";
        out << "      \"manual\": " << static_cast<int>(w.Manual) << ",\n";
        out << "      \"equ_type\": " << static_cast<int>(w.equType) << ",\n";
        out << "      \"is_bridge\": " << static_cast<int>(w.IsBridge) << ",\n";
        out << "      \"is_tunnel\": " << static_cast<int>(w.IsTunnel) << ",\n";
        out << "      \"is_curve\": " << static_cast<int>(w.IsCurve) << ",\n";
        out << "      \"is_joint\": " << static_cast<int>(w.IsJoint) << ",\n";
        out << "      \"is_sew\": " << static_cast<int>(w.IsSew) << ",\n";
        out << "      \"is_screw_hole\": " << static_cast<int>(w.IsScrewHole) << ",\n";
        out << "      \"is_guide_hole\": " << static_cast<int>(w.IsGuideHole) << ",\n";
        out << "      \"result\": " << JsonEscape(w.Result) << ",\n";
        out << "      \"according\": " << JsonEscape(w.According) << "\n";
        out << "    }";
        if (i + 1 != solve_info.WoundCount)
        {
            out << ",";
        }
        out << "\n";
    }
    out << "  ]\n";
    out << "}\n";
    out.close();

    ShutDown();
    return 0;
}

} // namespace

int main(int argc, char** argv)
{
    if (argc != 4)
    {
        std::cerr << "Usage: datasolve_runner <workdir> <tpb> <output_json>\n";
        return 1;
    }
    return RunAnalysis(argv[1], argv[2], argv[3]);
}
