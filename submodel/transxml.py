import xml.etree.ElementTree as ET
from xml.dom import minidom
import pandas as pd
from datetime import datetime, timedelta


# 把 Excel 事件日志转换成 XES
def transxml():
    # 读取Excel文件
    df = pd.read_excel(r'D:\SplitMinerForArena\char4\submodel\output\EventLog.xlsx')

    # 创建根节点
    root = ET.Element(
        'log',
        attrib={
            'xes.version': '1.0',
            'xes.features': 'nested-attributes',
            'openxes.version': '1.0RC7'
        }
    )
     # 创建 XES 扩展信息
    ET.SubElement(
        root,
        'extension',
        attrib={
            'name': 'Concept',
            'prefix': 'concept',
            'uri': 'http://www.xes-standard.org/concept.xesext'
        }
    )

    ET.SubElement(
        root,
        'extension',
        attrib={
            'name': 'Time',
            'prefix': 'time',
            'uri': 'http://www.xes-standard.org/time.xesext'
        }
    )

    ET.SubElement(
        root,
        'extension',
        attrib={
            'name': 'Organizational',
            'prefix': 'org',
            'uri': 'http://www.xes-standard.org/org.xesext'
        }
    )

    ET.SubElement(
        root,
        'extension',
        attrib={
            'name': 'Lifecycle',
            'prefix': 'lifecycle',
            'uri': 'http://www.xes-standard.org/lifecycle.xesext'
        }
    )

    # 指定活动分类器
    ET.SubElement(
        root,
        'classifier',
        attrib={
            'name': 'Activity',
            'keys': 'concept:name'
        }
    )

    # 创建元素工具函数
    def create_element(parent, tag, text=None, attributes=None):
        element = ET.SubElement(parent, tag)
        if text is not None:
            element.set('value', str(text))
        if attributes:
            for key, value in attributes.items():
                element.set(key, str(value))
        return element

    # 创建字典用于存储trace
    trace_dict = {}

    # 创建Event元素
    for _, row in df.iterrows():
        case_id = str(row['case_id'])
        activity = str(row['activity'])

        resource = '' if pd.isna(row['resource']) else str(row['resource'])

        start_time = pd.to_datetime(row['start_time'])
        end_time = pd.to_datetime(row['end_time'])

       
        # 如果该case_id的trace已存在，则添加event到该trace中
        if case_id in trace_dict:
            trace = trace_dict[case_id]
        else:
            trace = ET.SubElement(root, 'trace')
            create_element(trace, 'string', text=case_id, attributes={'key': 'concept:name'})
            create_element(trace, 'string', text='P2P purchasing eventlog', attributes={'key': 'creator'})
            trace_dict[case_id] = trace

        event = ET.SubElement(trace, 'event')
        create_element(event, 'string', text=activity, attributes={'key': 'concept:name'})
        create_element(event, 'string', text='start', attributes={'key': 'lifecycle:transition'})
        create_element(event, 'string', text=resource, attributes={'key': 'org:resource'})
        create_element(event, 'date', text=start_time.isoformat(), attributes={'key': 'time:timestamp'})  # Use ISO format
        create_element(event, 'string', text=activity, attributes={'key': 'Activity'})
        create_element(event, 'string', text=resource, attributes={'key': 'Resource'})

        event = ET.SubElement(trace, 'event')
        create_element(event, 'string', text=activity, attributes={'key': 'concept:name'})
        create_element(event, 'string', text='complete', attributes={'key': 'lifecycle:transition'})
        create_element(event, 'string', text=resource, attributes={'key': 'org:resource'})
        create_element(event, 'date', text=end_time.isoformat(), attributes={'key': 'time:timestamp'})  # Use ISO format
        create_element(event, 'string', text=activity, attributes={'key': 'Activity'})
        create_element(event, 'string', text=resource, attributes={'key': 'Resource'})

    # 创建XML文档对象
    tree = ET.ElementTree(root)
    xmlstr = ET.tostring(root, encoding='utf-8', xml_declaration=True)

    # 使用minidom解析XML字符串，添加换行和缩进
    xml_dom = minidom.parseString(xmlstr)
    pretty_xml = xml_dom.toprettyxml(indent="    ")

    # 写入XML文件
    with open(r'D:\SplitMinerForArena\char4\submodel\output\EventLog.xes', 'w', encoding='utf-8') as f:
        f.write(pretty_xml)


# if __name__ == "__main__":
#     transxml()