import pandas as pd
from datetime import datetime, timedelta

# 把 Arena 的“第多少分钟”，转换成流程挖掘能识别的标准时间戳
def convert_time(df):
    start_time = datetime(2024, 5, 1, 0, 0, 0)  # 初始时间

    # 转换start_time列为日期格式
    df['start_time'] = df['start_time'].apply(lambda x: start_time + timedelta(seconds=x))
    df['start_time'] = df['start_time'].dt.strftime('%Y-%m-%d %H:%M:%S')

    # 转换end_time列为日期格式
    df['end_time'] = df['end_time'].apply(lambda x: start_time + timedelta(seconds=x))
    df['end_time'] = df['end_time'].dt.strftime('%Y-%m-%d %H:%M:%S')

    return df
