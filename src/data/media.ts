export interface MediaLinkItem {
  id: string;
  title: string;
  subtitle: string;
  platform: '抖音' | 'Bilibili' | 'YouTube' | '外链';
  tag: string;
  date: string;
  externalUrl: string;
  coverUrl: string;
}

export const travelLinks: MediaLinkItem[] = [
  {
    id: 'qinggan-loop',
    title: '自驾青甘大环线',
    subtitle: '很多“野生”景点远比景区美多啦！跟随镜头探寻大西北的辽阔与自由。',
    platform: '抖音',
    tag: '公路自驾',
    date: '2025',
    externalUrl: 'https://open.douyin.com/player/video?vid=7122245769440005390&autoplay=1',
    coverUrl: 'https://images.unsplash.com/photo-1469854523086-cc02fe5d8800?w=800&auto=format&fit=crop&q=80',
  },
  {
    id: 'west-lake-sunset',
    title: '杭州西湖晴日漫步',
    subtitle: '待补充：把你的西湖、江南古镇或下一次旅途的 B 站 / 抖音 / YouTube 链接填进 src/data/media.ts 即可自动展示。',
    platform: '外链',
    tag: '城市漫游',
    date: '模板占位',
    externalUrl: 'https://www.bilibili.com/',
    coverUrl: 'https://images.unsplash.com/photo-1506744038136-46273834b3fb?w=800&auto=format&fit=crop&q=80',
  },
];

export const gamingLinks: MediaLinkItem[] = [
  {
    id: 'gaming-template-1',
    title: '主机与单机高光时刻',
    subtitle: '后续迭代入口：在 src/data/media.ts 中填入你的 B 站 / YouTube 录屏链接，自动生成跳转卡片。',
    platform: 'Bilibili',
    tag: '单机冒险',
    date: '待补充',
    externalUrl: 'https://www.bilibili.com/',
    coverUrl: 'https://images.unsplash.com/photo-1538481199705-c710c4e965fc?w=800&auto=format&fit=crop&q=80',
  },
  {
    id: 'gaming-template-2',
    title: '极客外设与桌面折腾志',
    subtitle: '记录键盘、手柄、显示器与桌面光影搭配，支持任意外链或独立 HTML 展示页。',
    platform: 'YouTube',
    tag: '桌搭外设',
    date: '待补充',
    externalUrl: 'https://www.youtube.com/',
    coverUrl: 'https://images.unsplash.com/photo-1612287230202-1bf1d85d1bdf?w=800&auto=format&fit=crop&q=80',
  },
];
