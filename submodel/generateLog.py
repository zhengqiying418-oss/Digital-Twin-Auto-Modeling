import pandas as pd
import os
import re
from time_conversion import convert_time

def genaratelog():
    # 第一部分：处理TXT文件并合并为Excel
    # 把同一道工序产生的多个 txt 文件合并
    directory = r'D:\SplitMinerForArena\char4\submodel\output\txt'
    txt_files = [file for file in os.listdir(directory) if file.endswith('.txt')]
    skiprows = 5
    merged_data = {}
    output_paths = {}

    for file in txt_files:
        match = re.match(r'(.+?)(\d+)\.txt$', file)
        if match:
            prefix = match.group(1)
            suffix = int(match.group(2))
            if prefix not in merged_data:
                merged_data[prefix] = {1: None, 2: None, 3: None}
                output_dir = os.path.join(directory, 'excel')
                os.makedirs(output_dir, exist_ok=True)
                output_paths[prefix] = os.path.join(output_dir, f'{prefix}_data_combined.xlsx')
            file_path = os.path.join(directory, file)
            df = pd.read_csv(file_path, skiprows=skiprows, index_col=False)
            merged_data[prefix][suffix] = df

    for prefix, data_dict in merged_data.items():
        merged_df = pd.concat(data_dict.values(), axis=1)
        merged_df['event'] = prefix
        merged_df.to_excel(output_paths[prefix], index=False)
        print(f'Data from {prefix} files merged and saved to {output_paths[prefix]}')

    # 第二部分：合并所有data_combined.xlsx文件为All.xlsx
    excel_subdirectory = os.path.join(directory, 'excel')
    xlsx_files = [os.path.join(excel_subdirectory, file) for file in os.listdir(excel_subdirectory) if file.endswith('data_combined.xlsx')]
    df_all = pd.DataFrame()
    for file in xlsx_files:
        df = pd.read_excel(file)
        df_all = pd.concat([df_all, df],ignore_index=True)
    df_all.to_excel(os.path.join(excel_subdirectory, "All.xlsx"), index=False)

    # 第三部分：读取All.xlsx，处理数据，并写入新的EventLog.xlsx
    # 把流水账拼成一张规范的事件日志
    input_file = os.path.join(excel_subdirectory, "All.xlsx")
    df_all = pd.read_excel(input_file)
    df_all.rename(
    columns={
        df_all.columns[3]: 'start_time',
        df_all.columns[2]: 'end_time',
        df_all.columns[5]: 'case_id',
        df_all.columns[6]: 'activity',
        df_all.columns[1]: 'resource_index'
    },
    inplace=True
)
    # 读取资源集合表，并把 resourceIndex 映射为真实人名
    resource_set_file = r'D:\SplitMinerForArena\char4\submodel\resource.xlsx'
    resource_set_df = pd.read_excel(resource_set_file)
    resource_set_df.rename(
    columns={
        'Activity': 'activity',
        'Resource_Set': 'resource_set'
    },
    inplace=True
)

    # 清理活动名称前后空格
    resource_set_df['activity'] = (resource_set_df['activity'].astype(str).str.strip())
    df_all['activity'] = (df_all['activity'].astype(str).str.strip())
    resource_set_map = {}
    for _, row in resource_set_df.iterrows():
        activity = str(row['activity']).strip()
        resources = [
            ' '.join(name.split())
            for name in str(row['resource_set']).split(',')
            if name.strip()
        ]
        resource_set_map[activity] = resources
    # 根据 activity + resourceIndex 获取真实资源名称
    def get_resource_name(row):
        activity = str(row['activity']).strip()
        try:
            resource_index = int(float(row['resource_index']))
        except (ValueError, TypeError):
            return ''

        resources = resource_set_map.get(activity, [])
        # Arena resource Set成员索引从1开始
        if 1 <= resource_index <= len(resources):
            return resources[resource_index - 1]

        return ''

    df_all['resource'] = df_all.apply(get_resource_name,axis=1)
    df_filtered = df_all[df_all['case_id'] != -1].copy()
    df_finish = convert_time(df_filtered)
    df_finish = df_finish[['case_id', 'activity', 'start_time', 'end_time', 'resource']]
    df_finish = df_finish.sort_values(by=['case_id', 'start_time','end_time'])
    output_file = r'D:\SplitMinerForArena\char4\submodel\output\EventLog.xlsx'
    df_finish.to_excel(output_file, index=False)

# if __name__ == "__main__":
#     genaratelog()