export interface MusicTrack {
  id: string;
  title: string;
  artist: string;
  album: string;
  mood: string;
  /** Optional NetEase Cloud Music song ID for embedded playback */
  neteaseId?: string;
  /** Direct search/play links — zero local MP3 bloat */
  youtubeUrl: string;
  neteaseUrl: string;
  note?: string;
}

/**
 * Link-based playlist (replaces the 138 MB local MP3 bundle).
 * Add neteaseId or youtubeUrl directly to expand your music wall.
 */
export const playlist: MusicTrack[] = [
  {
    id: 'sibendouyueqiu',
    title: '私奔到月球',
    artist: '五月天 & 陈绮贞',
    album: '离开地球表面 Jump!',
    mood: '轻快浪漫',
    neteaseId: '386538',
    neteaseUrl: 'https://music.163.com/#/song?id=386538',
    youtubeUrl: 'https://music.youtube.com/search?q=五月天+陈绮贞+私奔到月球',
    note: '一二三牵着手，四五六抬起头。',
  },
  {
    id: 'houqingchunqideshi',
    title: '后青春期的诗',
    artist: '五月天',
    album: '后青春期的诗',
    mood: '青春叙事',
    neteaseId: '386729',
    neteaseUrl: 'https://music.163.com/#/song?id=386729',
    youtubeUrl: 'https://music.youtube.com/search?q=五月天+后青春期的诗',
    note: '然后呢，一起走吧。',
  },
  {
    id: 'ganbei',
    title: '干杯',
    artist: '五月天',
    album: '第二人生',
    mood: '热血怀旧',
    neteaseId: '385763',
    neteaseUrl: 'https://music.163.com/#/song?id=385763',
    youtubeUrl: 'https://music.youtube.com/search?q=五月天+干杯',
    note: '会不会有一天，时间真的能倒退。',
  },
  {
    id: 'zhizu',
    title: '知足',
    artist: '五月天',
    album: '知足 最真杰作选',
    mood: '温柔治愈',
    neteaseId: '38592976',
    neteaseUrl: 'https://music.163.com/#/song?id=38592976',
    youtubeUrl: 'https://music.youtube.com/search?q=五月天+知足',
    note: '如果我爱上你的笑容，要怎么收藏要怎么拥有。',
  },
  {
    id: 'ruguowomenbucengxiangyu',
    title: '如果我们不曾相遇',
    artist: '五月天',
    album: '自传',
    mood: '深夜单曲',
    neteaseId: '418602084',
    neteaseUrl: 'https://music.163.com/#/song?id=418602084',
    youtubeUrl: 'https://music.youtube.com/search?q=五月天+如果我们不曾相遇',
  },
  {
    id: 'zuihaodeyitian',
    title: '最好的一天',
    artist: '五月天',
    album: '自传',
    mood: '元气满分',
    neteaseId: '422094291',
    neteaseUrl: 'https://music.163.com/#/song?id=422094291',
    youtubeUrl: 'https://music.youtube.com/search?q=五月天+最好的一天',
  },
  {
    id: 'zuizhongyaodexiaoshi',
    title: '最重要的小事',
    artist: '五月天',
    album: '为爱而生',
    mood: '细腻温柔',
    neteaseId: '386796',
    neteaseUrl: 'https://music.163.com/#/song?id=386796',
    youtubeUrl: 'https://music.youtube.com/search?q=五月天+最重要的小事',
  },
  {
    id: 'tianshi',
    title: '天使',
    artist: '五月天',
    album: '为爱而生',
    mood: '安静陪伴',
    neteaseId: '386791',
    neteaseUrl: 'https://music.163.com/#/song?id=386791',
    youtubeUrl: 'https://music.youtube.com/search?q=五月天+天使',
  },
  {
    id: 'lianaiing',
    title: '恋爱 ing',
    artist: '五月天',
    album: '知足 最真杰作选',
    mood: '元气满分',
    neteaseId: '386844',
    neteaseUrl: 'https://music.163.com/#/song?id=386844',
    youtubeUrl: 'https://music.youtube.com/search?q=五月天+恋爱ing',
  },
  {
    id: 'woyouchulianle',
    title: '我又初恋了',
    artist: '五月天',
    album: '为爱而生',
    mood: '轻快浪漫',
    neteaseId: '386787',
    neteaseUrl: 'https://music.163.com/#/song?id=386787',
    youtubeUrl: 'https://music.youtube.com/search?q=五月天+我又初恋了',
  },
  {
    id: 'yiqanggeshiji',
    title: '一千个世纪',
    artist: '五月天',
    album: '为爱而生',
    mood: '青春叙事',
    neteaseId: '386778',
    neteaseUrl: 'https://music.163.com/#/song?id=386778',
    youtubeUrl: 'https://music.youtube.com/search?q=五月天+一千个世纪',
  },
  {
    id: 'yinweiqisuoyiwo',
    title: '因为你 所以我',
    artist: '五月天',
    album: '单曲',
    mood: '温柔治愈',
    neteaseId: '1807799505',
    neteaseUrl: 'https://music.163.com/#/song?id=1807799505',
    youtubeUrl: 'https://music.youtube.com/search?q=五月天+因为你所以我',
  },
  {
    id: 'weiniziexiazheshouqingge',
    title: '为你写下这首情歌',
    artist: '五月天',
    album: '单曲',
    mood: '深夜单曲',
    neteaseId: '2005579495',
    neteaseUrl: 'https://music.163.com/#/song?id=2005579495',
    youtubeUrl: 'https://music.youtube.com/search?q=五月天+为你写下这首情歌',
  },
  {
    id: 'rangwozhaoguni',
    title: '让我照顾你',
    artist: '五月天',
    album: '温柔',
    mood: '温柔治愈',
    neteaseId: '386464',
    neteaseUrl: 'https://music.163.com/#/song?id=386464',
    youtubeUrl: 'https://music.youtube.com/search?q=五月天+让我照顾你',
  },
  {
    id: 'xiangqingtianxiangyutian',
    title: '像晴天像雨天',
    artist: '汪苏泷',
    album: '难哄 影视原声带',
    mood: '夏日微风',
    neteaseUrl: 'https://music.163.com/#/search/m/?s=%E6%B1%AA%E8%8B%8F%E6%B3%B7+%E5%83%8F%E6%99%B4%E5%A4%A9%E5%83%8F%E9%9B%A8%E5%A4%A9',
    youtubeUrl: 'https://music.youtube.com/search?q=汪苏泷+像晴天像雨天',
  },
];
