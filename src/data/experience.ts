export interface ExperienceItem {
  id: string;
  org: string;
  shortName: string;
  dept: string;
  shortDept: string;
  role: string;
  period: string;
  status: string;
  location: string;
  accent: string;
  logo?: string;
  tags: string[];
  highlights: string[];
}

export const experiences: ExperienceItem[] = [
  {
    id: 'ant',
    org: '蚂蚁集团',
    shortName: 'Ant Group',
    dept: '财保事业群 AILab',
    shortDept: '财保 AILab · AI 应用',
    role: '应用开发工程师',
    period: '2024.9 — 至今',
    status: '在职',
    location: '杭州 · 黄龙国际中心',
    accent: '#1677FF',
    logo: '/logos/ant-group.svg',
    tags: ['Java', 'Spring Boot', 'AI / LLM', 'RAG', '微服务'],
    highlights: [
      '负责财险 / 寿险业务线 AI 能力落地，基于大语言模型开发智能核保与理赔辅助系统。',
      '参与 AILab 内部平台建设，搭建模型推理服务链路并持续优化吞吐与响应时延。',
      '主导业务中台微服务拆分与治理，推进存量核心服务向云原生架构演进。',
      '与算法团队深度协作，落地保险垂直场景 RAG 检索增强问答方案。',
    ],
  },
  {
    id: 'huawei',
    org: '华为技术有限公司',
    shortName: 'Huawei',
    dept: '昇腾推理开发部',
    shortDept: '昇腾推理 · 引擎开发',
    role: '推理开发工程师',
    period: '2022.10 — 2024.9',
    status: '已离职',
    location: '杭州 · 滨江区',
    accent: '#C7000B',
    tags: ['C++', 'Python', '昇腾 NPU', '模型量化', '推理引擎'],
    highlights: [
      '负责昇腾 AI 推理引擎（AscendCL / MindSpore Lite）核心模块开发与性能调优。',
      '主导自动量化工具链建设，实现 INT8 / FP16 混合量化，边端推理吞吐提升 40%+。',
      '参与 Atlas 系列硬件自定义算子库设计与接口封装，支撑多模态模型高效部署。',
      '配合生态团队完成 PyTorch / ONNX 主流模型在昇腾平台的适配验证与文档沉淀。',
    ],
  },
  {
    id: 'zju',
    org: '浙江大学',
    shortName: 'ZJU',
    dept: '信息与电子工程学院（信电学院）',
    shortDept: '信电学院 · 本科 & 硕士',
    role: '本科 & 硕士',
    period: '2015.9 — 2022.9',
    status: '已毕业',
    location: '杭州 · 玉泉 / 紫金港',
    accent: '#003F88',
    logo: '/logos/zju.svg',
    tags: ['信息与通信工程', '信号处理', '深度学习', '算法与系统'],
    highlights: [
      '在求是园度过七年本硕时光，夯实计算机系统、数据结构、算法与电子信息工程基础。',
      '深入研究智能信息处理与深度学习推理优化，形成从底层硬件到上层应用的工程视角。',
      '热爱校园生活、音乐与户外运动，在西湖畔留下了很多珍贵回忆。',
    ],
  },
];
