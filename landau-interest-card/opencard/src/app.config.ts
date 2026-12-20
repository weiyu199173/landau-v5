/// <reference types="@open-dy/vibecoding-sdk-opencard/types/opencard" />

export default defineAppConfig({
  renderType: 'lynx',
  pages: ['pages/index/index'],
  window: {
    backgroundTextStyle: 'light',
    navigationBarBackgroundColor: '#05090F',
    navigationBarTitleText: '波的叠加实验',
    navigationBarTextStyle: 'white',
  },
  compileType: 'card',
  cardRenderType: 'webview',
});
