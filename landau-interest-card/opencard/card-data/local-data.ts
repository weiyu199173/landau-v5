import type { CardData } from './types'

export const localCardData: CardData = {
  contractVersion: '1.0.0',
  displayMode: 'interactive',
  experiment: {
    title: '叠加实验',
    subtitle: '同频同向行波',
    waves: {
      '0-1': 'https://lf-aihub.douyinpic.com/obj/developer/card_7721481018108316452_ext/639ba08ca013.png',
      '90-1': 'https://lf-aihub.douyinpic.com/obj/developer/card_7721481018108316452_ext/05d0e3f3029b.png',
      '180-1': 'https://lf-aihub.douyinpic.com/obj/developer/card_7721481018108316452_ext/63d4fcf3d921.png',
      '0-0.5': 'https://lf-aihub.douyinpic.com/obj/developer/card_7721481018108316452_ext/e1f516247f2c.png',
      '90-0.5': 'https://lf-aihub.douyinpic.com/obj/developer/card_7721481018108316452_ext/62ad95182a40.png',
      '180-0.5': 'https://lf-aihub.douyinpic.com/obj/developer/card_7721481018108316452_ext/af4644053924.png',
    },
  },
  views: {
    initial: {
      title: '波的叠加',
      subtitle: '改变相位与振幅，观察合成波',
      highlight: '等幅反相时，两列波能否全程相消？',
    },
    expanded: {
      title: '从一列波到弯曲时空',
      body: '在同一模型里核对波形、公式与合成振幅，再继续阅读八卷数理导览。',
      tags: ['免费免登录', '本地计算'],
    },
  },
  meta: {
    source: 'packaged',
  },
}
