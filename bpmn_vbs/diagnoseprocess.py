import xml.etree.ElementTree as ET

def parse_bpmn(file_path):
    tree=ET.parse(file_path)
    root=tree.getroot()
    ns={"bpmn":"http://www.omg.org/spec/BPMN/20100524/MODEL"}

    nodes={}

    for tag in ["task","userTask","serviceTask","manualTask"]:
        for node in root.findall(".//bpmn:"+tag,ns):
            node_id=node.attrib.get("id")
            name=node.attrib.get("name",node_id)
            nodes[node_id]=("Activity",name)

    for tag in ["exclusiveGateway","parallelGateway","inclusiveGateway","complexGateway"]:
        for g in root.findall(".//bpmn:"+tag,ns):
            node_id=g.attrib.get("id")
            nodes[node_id]=("Gateway",tag)

    flows=[]

    for flow in root.findall(".//bpmn:sequenceFlow",ns):
        source=flow.attrib.get("sourceRef")
        target=flow.attrib.get("targetRef")
        flows.append((source,target))

    return nodes,flows


def node_similarity(n1,n2):
    return set(n1.values())==set(n2.values())


def node_difference(n1,n2):
    set1=set(n1.values())
    set2=set(n2.values())
    return {"新增节点":list(set2-set1),"缺少节点":list(set1-set2)}


def flow_similarity(nodes1,flows1,nodes2,flows2):
    flow_set1=set()
    flow_set2=set()

    for s,t in flows1:
        if s in nodes1 and t in nodes1:
            flow_set1.add((nodes1[s],nodes1[t]))

    for s,t in flows2:
        if s in nodes2 and t in nodes2:
            flow_set2.add((nodes2[s],nodes2[t]))

    return flow_set1==flow_set2


def flow_difference(nodes1,flows1,nodes2,flows2):
    f1=set()
    f2=set()

    for s,t in flows1:
        if s in nodes1 and t in nodes1:
            f1.add((nodes1[s],nodes1[t]))

    for s,t in flows2:
        if s in nodes2 and t in nodes2:
            f2.add((nodes2[s],nodes2[t]))

    return {"新增连接":list(f2-f1),"删除连接":list(f1-f2)}


def diagnose(original_bpmn,updated_bpmn):

    nodes_o,flows_o=parse_bpmn(original_bpmn)
    nodes_n,flows_n=parse_bpmn(updated_bpmn)

    node_same=node_similarity(nodes_o,nodes_n)
    flow_same=flow_similarity(nodes_o,flows_o,nodes_n,flows_n)

    task_o=sum(1 for v in nodes_o.values() if v[0]=="Activity")
    task_n=sum(1 for v in nodes_n.values() if v[0]=="Activity")

    gateway_o=sum(1 for v in nodes_o.values() if v[0]=="Gateway")
    gateway_n=sum(1 for v in nodes_n.values() if v[0]=="Gateway")

    print("节点数量:",len(nodes_o),"→",len(nodes_n))
    print("任务节点数量:",task_o,"→",task_n)
    print("网关节点数量:",gateway_o,"→",gateway_n)
    print("节点一致:",node_same)
    print("控制流一致:",flow_same)

    print("\n------节点变化------")
    print(node_difference(nodes_o,nodes_n))

    print("\n------流程连接变化------")
    print(flow_difference(nodes_o,flows_o,nodes_n,flows_n))

    print("\n------最终判断------")

    if node_same and flow_same:
        print("流程顺序与预期一致")
    else:
        print("流程顺序与预期存在差异")


# if __name__=="__main__":

#     original=r"D:\SplitMinerForArena\char4\PurchasingExample_bpmn.bpmn"
#     updated=r"D:\SplitMinerForArena\char4\submodel\output\EventLog.bpmn"

#     diagnose(original,updated)

def run_diagnosis(updated_bpmn):

    original=r"D:\SplitMinerForArena\char4\PurchasingExample_bpmn.bpmn"

    diagnose(original,updated_bpmn)