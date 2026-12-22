import os
import json
import subprocess
import re
import pandas as pd


# ============================================================
# 1. 基础名称处理
# ============================================================

def clean_name(name):
    """
    用于生成合法的 VBA 变量名
    """
    if not name:
        return "Node"

    name = str(name)

    # 处理特殊字符
    for c in [
        " ", "-", "'", ",", "(", ")", "/", "\\",
        ".", ":", ";", "&", "?", "!", "[", "]"
    ]:
        name = name.replace(c, "_")

    # 连续下划线压缩
    name = re.sub(r"_+", "_", name)

    # VBA变量不能以数字开头
    if name and name[0].isdigit():
        name = "N_" + name

    return name


def clean_display_name(name):
    """
    用于Arena模块的 Data("Name")
    保留原始名称，但删除VBS字符串中可能造成问题的双引号。
    """
    if not name:
        return ""

    name = str(name)

    # VBA字符串中的双引号必须转义
    name = name.replace('"', '""')

    return name


def normalize_activity_name(name):
    """
    用于 JSON Activity 与 parameters.xlsx Activity 的匹配。

    主要解决：
    Supplier's ↔ Suppliers
    大小写
    多余空格
    """
    if name is None:
        return ""

    s = str(name).strip().lower()

    # 统一 apostrophe
    s = s.replace("’", "'")

    # Supplier's -> Suppliers
    s = s.replace("supplier's", "suppliers")

    # 删除其他 apostrophe
    s = s.replace("'", "")

    # 去掉多余空格
    s = re.sub(r"\s+", " ", s)

    return s


# ============================================================
# 2. 读取 parameters.xlsx
# ============================================================

def load_parameters(parameter_file):

    print("\n========== Loading Parameters ==========")
    print("Parameter file:", parameter_file)

    # ----------------------------
    # Delay
    # ----------------------------
    delay_df = pd.read_excel(
        parameter_file,
        sheet_name="Delay"
    )

    delay_map = {}

    for _, row in delay_df.iterrows():

        activity = normalize_activity_name(
            row["Activity"]
        )

        expression = row["Delay_Function"]

        if pd.isna(expression):
            continue

        expression = str(expression).strip()

        delay_map[activity] = expression

    print("Delay parameters:", len(delay_map))

    # ----------------------------
    # Resource
    # ----------------------------
    resource_df = pd.read_excel(
        parameter_file,
        sheet_name="resource"
    )

    resource_map = {}

    for _, row in resource_df.iterrows():

        activity = normalize_activity_name(
            row["Activity"]
        )

        resource_set = row["Resource_Set"]

        if pd.isna(resource_set):
            continue

        resource_set = str(resource_set).strip()

        capacity = row["Resource_Number"]

        if pd.isna(capacity):
            capacity = 1

        requirement = row["Resource_Requirement"]

        if pd.isna(requirement):
            requirement = 1

        resource_map[activity] = {
            "resource_set": resource_set,
            "capacity": int(capacity),
            "requirement": int(requirement)
        }

    print("Resource parameters:", len(resource_map))

    # ----------------------------
    # Arrival
    # ----------------------------
    arrival_df = pd.read_excel(
        parameter_file,
        sheet_name="Arrival"
    )

    arrival_expression = None

    if not arrival_df.empty:

        expression = arrival_df.iloc[0]["Expression"]

        if not pd.isna(expression):
            arrival_expression = str(
                expression
            ).strip()

    print("Arrival expression:", arrival_expression)

    # ----------------------------
    # Gateway
    # ----------------------------
    gateway_df = pd.read_excel(
        parameter_file,
        sheet_name="Gateway"
    )

    gateway_map = {}

    for _, row in gateway_df.iterrows():

        gateway_id = str(
            row["Gateway"]
        ).strip()

        source = normalize_activity_name(
            row["Source"]
        )

        branch = normalize_activity_name(
            row["Branch"]
        )

        probability = row["Probability"]

        if pd.isna(probability):
            continue

        probability = float(probability)

        if gateway_id not in gateway_map:
            gateway_map[gateway_id] = []

        gateway_map[gateway_id].append({
            "source": source,
            "branch": branch,
            "probability": probability
        })

    print("Gateway parameters:", len(gateway_map))

    # ----------------------------
    # Loop
    # ----------------------------
    try:

        loop_df = pd.read_excel(
            parameter_file,
            sheet_name="Loop"
        )

    except Exception:

        loop_df = pd.DataFrame()

    print("Loop parameters:", len(loop_df))

    return {
        "delay": delay_map,
        "resource": resource_map,
        "arrival": arrival_expression,
        "gateway": gateway_map,
        "loop": loop_df
    }


# ============================================================
# 3. 生成VBS
# ============================================================

def generate_vbs(json_file, parameter_file):

    # --------------------------------------------------------
    # 读取 JSON
    # --------------------------------------------------------

    with open(
        json_file,
        "r",
        encoding="utf-8"
    ) as f:

        data = json.load(f)

    # --------------------------------------------------------
    # 读取参数
    # --------------------------------------------------------

    params = load_parameters(
        parameter_file
    )

    delay_map = params["delay"]
    resource_map = params["resource"]
    arrival_expression = params["arrival"]
    gateway_map = params["gateway"]

    # --------------------------------------------------------
    # VBS代码
    # --------------------------------------------------------

    vbs = []

    visited = set()

    # BPMN node_id -> VBA变量
    node_modules = {}

    # VBA变量名称防重复
    used_variables = set()

    # Arena Resource
    created_resources = {}

    # --------------------------------------------------------
    # 坐标
    # --------------------------------------------------------

    x = 1400
    y = 700

    def get_position():

        nonlocal x, y

        pos = (x, y)

        x += 1200

        if x > 7200:

            x = 1400
            y += 800

        return pos

    # --------------------------------------------------------
    # 模块编号
    # --------------------------------------------------------

    module_index = {
        "Create": 0,
        "Dispose": 0,
        "Decide": 0
    }

    # ========================================================
    # 生成唯一变量名
    # ========================================================

    def get_unique_variable(base_name):

        base_name = clean_name(base_name)

        if not base_name:
            base_name = "Node"

        var = base_name

        counter = 2

        while var in used_variables:

            var = (
                base_name
                + "_"
                + str(counter)
            )

            counter += 1

        used_variables.add(var)

        return var

    # ========================================================
    # 创建 Resource
    # ========================================================

    def create_resource_if_needed(
        resource_set,
        capacity
    ):

        if resource_set in created_resources:

            return created_resources[
                resource_set
            ]

        resource_index = (
            len(created_resources)
            + 1
        )

        resource_var = (
            "Res"
            + str(resource_index)
        )

        safe_resource_name = (
            "Resource_"
            + str(resource_index)
        )

        vbs.append(
            f'Set {resource_var}=Model.Modules.Create("BasicProcess","Resource",0,0)\n'
        )

        vbs.append(
            f'{resource_var}.Data("Name")="{safe_resource_name}"\n'
        )

        vbs.append(
            f'{resource_var}.Data("Capacity")="{capacity}"\n'
        )

        created_resources[
            resource_set
        ] = safe_resource_name

        print(
            "RESOURCE:",
            safe_resource_name,
            "Capacity:",
            capacity
        )

        return safe_resource_name

    # ========================================================
    # 创建模块
    # ========================================================

    def create_module(
        node_id,
        module,
        prefix,
        node
    ):

        px, py = get_position()

        raw_name = node.get(
            "name",
            node_id
        )

        display_name = (
            clean_display_name(
                raw_name
            )
        )

        normalized_name = (
            normalize_activity_name(
                raw_name
            )
        )

        # ----------------------------------------------------
        # Create
        # ----------------------------------------------------

        if module == "Create":

            module_index["Create"] += 1

            var = (
                "Create"
                + str(
                    module_index["Create"]
                )
            )

            display_name = var

        # ----------------------------------------------------
        # Dispose
        # ----------------------------------------------------

        elif module == "Dispose":

            module_index["Dispose"] += 1

            var = (
                "Dispose"
                + str(
                    module_index["Dispose"]
                )
            )

            display_name = var

        # ----------------------------------------------------
        # Decide
        # ----------------------------------------------------

        elif module == "Decide":

            module_index["Decide"] += 1

            var = (
                "Decide"
                + str(
                    module_index["Decide"]
                )
            )

            display_name = var

        # ----------------------------------------------------
        # Process
        # ----------------------------------------------------

        else:

            base_var = (
                prefix
                + clean_name(
                    display_name
                )
            )

            var = get_unique_variable(
                base_var
            )

        # ====================================================
        # Create Arena Module
        # ====================================================

        vbs.append(
            f'Set {var}=Model.Modules.Create("BasicProcess","{module}",{px},{py})\n'
        )

        vbs.append(
            f'{var}.Data("Name")="{display_name}"\n'
        )

        # ====================================================
        # CREATE
        # ====================================================

        if module == "Create":

            # Arrival
            if arrival_expression:

                vbs.append(
                    f'{var}.Data("Expression")="{arrival_expression}"\n'
                )

                print(
                    "ARRIVAL:",
                    arrival_expression
                )

        # ====================================================
        # PROCESS
        # ====================================================

        elif module == "Process":

            # ------------------------------------------------
            # Action
            # ------------------------------------------------

            vbs.append(
                f'{var}.Data("Action")="Seize Delay Release"\n'
            )

            # ------------------------------------------------
            # Delay
            # ------------------------------------------------

            expression = delay_map.get(
                normalized_name,
                "0"
            )

            vbs.append(
                f'{var}.Data("DelayType")="Expression"\n'
            )

            # 与你的原代码保持一致
            vbs.append(
                f'{var}.Data("Units")="Minutes"\n'
            )

            vbs.append(
                f'{var}.Data("Expression")="{expression}"\n'
            )

            print(
                "DELAY:",
                raw_name,
                "->",
                expression
            )

            # ------------------------------------------------
            # Resource
            # ------------------------------------------------

            resource_info = resource_map.get(
                normalized_name
            )

            if resource_info:

                resource_set = (
                    resource_info[
                        "resource_set"
                    ]
                )

                capacity = (
                    resource_info[
                        "capacity"
                    ]
                )

                requirement = (
                    resource_info[
                        "requirement"
                    ]
                )

                safe_resource_name = (
                    create_resource_if_needed(
                        resource_set,
                        capacity
                    )
                )

                # Resource Type
                vbs.append(
                    f'{var}.Data("Resource Type(1)")="Resource"\n'
                )

                # Resource Name
                vbs.append(
                    f'{var}.Data("Resource Name(1)")="{safe_resource_name}"\n'
                )

                # Resource Quantity
                vbs.append(
                    f'{var}.Data("Resource Quantity(1)")="{requirement}"\n'
                )

                print(
                    "RESOURCE:",
                    raw_name,
                    "->",
                    safe_resource_name,
                    "Capacity:",
                    capacity,
                    "Requirement:",
                    requirement
                )

            else:

                print(
                    "WARNING: No resource parameter:",
                    raw_name
                )

        # ====================================================
        # DECIDE
        # ====================================================

        elif module == "Decide":

            vbs.append(
                f'{var}.Data("Type")="2-way by Chance"\n'
            )

            # ------------------------------------------------
            # Gateway参数
            # ------------------------------------------------

            gateway_info = gateway_map.get(
                node_id,
                []
            )

            if len(gateway_info) >= 2:

                # Arena Percent True
                #
                # 这里默认：
                # targetRef[0] -> No
                # targetRef[1] -> Yes
                #
                # Percent True = 第二个分支概率

                yes_probability = (
                    gateway_info[1][
                        "probability"
                    ]
                )

                percent_true = (
                    yes_probability
                    * 100
                )

            elif len(gateway_info) == 1:

                percent_true = (
                    gateway_info[0][
                        "probability"
                    ]
                    * 100
                )

            else:

                percent_true = 50

                print(
                    "WARNING: No gateway parameter:",
                    node_id
                )

            # 保留最多4位小数
            percent_true = round(
                percent_true,
                4
            )

            vbs.append(
                f'{var}.Data("Percent True")="{percent_true}"\n'
            )

            print(
                "GATEWAY:",
                node_id,
                "Percent True:",
                percent_true
            )

        # ====================================================
        # 保存映射
        # ====================================================

        node_modules[
            node_id
        ] = var

    # ========================================================
    # 4. 遍历BPMN
    # ========================================================

    def traverse(node_id):

        if (
            node_id in visited
            or node_id not in data
        ):
            return

        visited.add(node_id)

        node = data[node_id]

        module = node.get(
            "module",
            ""
        )

        # ----------------------------------------------------
        # Start Event
        # ----------------------------------------------------

        if module == "startEvent":

            create_module(
                node_id,
                "Create",
                "Create_",
                node
            )

        # ----------------------------------------------------
        # Task
        # ----------------------------------------------------

        elif module == "task":

            create_module(
                node_id,
                "Process",
                "Process_",
                node
            )

        # ----------------------------------------------------
        # Decide
        # ----------------------------------------------------

        elif module == "decide":

            create_module(
                node_id,
                "Decide",
                "Decide_",
                node
            )

        # ----------------------------------------------------
        # End Event
        # ----------------------------------------------------

        elif module == "endEvent":

            create_module(
                node_id,
                "Dispose",
                "Dispose_",
                node
            )

        # ----------------------------------------------------
        # exclusiveGateway
        #
        # 如果是普通BPMN gateway，
        # 你的JSON中已经另外生成decide，
        # 所以这里继续跳过。
        # ----------------------------------------------------

        elif module == "exclusiveGateway":

            pass

        # ----------------------------------------------------
        # 下一节点
        # ----------------------------------------------------

        targets = node.get(
            "targetRef",
            []
        )

        if isinstance(
            targets,
            str
        ):

            targets = targets.split(",")

        for target in targets:

            target = target.strip()

            if target:

                traverse(target)

    # ========================================================
    # 5. 创建 Connection
    # ========================================================

    def create_connections():

        print(
            "\n========== Creating Connections =========="
        )

        for node_id, node in data.items():

            if node_id not in node_modules:

                continue

            source = node_modules[
                node_id
            ]

            source_type = node.get(
                "module",
                ""
            )

            targets = node.get(
                "targetRef",
                []
            )

            if isinstance(
                targets,
                str
            ):

                targets = targets.split(",")

            for index, target_id in enumerate(
                targets
            ):

                target_id = (
                    target_id.strip()
                )

                if (
                    target_id
                    not in node_modules
                ):

                    continue

                target = node_modules[
                    target_id
                ]

                # =========================================
                # Decide
                # =========================================

                if source_type == "decide":

                    if index == 0:

                        label = (
                            "Next Label No"
                        )

                    else:

                        label = (
                            "Next Label Yes"
                        )

                    vbs.append(
                        f'''Model.Connections.Create _
{source}.Shape, _
{target}.Shape, _
"{label}"

'''
                    )

                # =========================================
                # 普通连接
                # =========================================

                else:

                    vbs.append(
                        f'''Model.Connections.Create _
{source}.Shape, _
{target}.Shape

'''
                    )

                print(
                    "CONNECT:",
                    node_id,
                    "->",
                    target_id
                )

    # ========================================================
    # 6. 从Start Event开始遍历
    # ========================================================

    start_found = False

    for node_id, node in data.items():

        if node.get(
            "module"
        ) == "startEvent":

            traverse(
                node_id
            )

            start_found = True

            break

    if not start_found:

        print(
            "WARNING: No startEvent found."
        )

    # ========================================================
    # 7. 创建连接
    # ========================================================

    create_connections()

    # ========================================================
    # 8. 输出文件
    # ========================================================

    output = (
        os.path.splitext(
            json_file
        )[0]
        + ".vbs"
    )

    with open(
        output,
        "w",
        encoding="utf-8"
    ) as f:

        # ====================================================
        # VBS Header
        # ====================================================

        f.write(
'''
On Error Resume Next

Set app=createobject("arena.application")

app.visible=true

Set Model=app.models.add()

Model.ActiveView.AutoConnect = False
Model.ActiveView.SmartConnections = True

Dim xValues(1)
Dim yValues(1)

xValues(0)=0
xValues(1)=0

yValues(0)=0
yValues(1)=0

'''
        )

        # ====================================================
        # Modules + Parameters + Connections
        # ====================================================

        for line in vbs:

            f.write(line)

        # ====================================================
        # Model Parameters
        # ====================================================

        f.write(
'''
Model.ReplicationLength = 8

Model.BaseTimeUnits = 2

'''
        )

    print(
        "\nGenerated:",
        output
    )

    # ========================================================
    # 9. 自动执行VBS
    # ========================================================

    subprocess.run(
        [
            "wscript",
            output
        ]
    )


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    json_file = (
        r"D:\SplitMinerForArena\char4\bpmn_vbs\output"
        r"\note_light_json_final_parameter.json"
    )

    parameter_file = (
        r"D:\SplitMinerForArena\char4\bpmn_vbs\output"
        r"\parameters.xlsx"
    )

    generate_vbs(
        json_file,
        parameter_file
    )