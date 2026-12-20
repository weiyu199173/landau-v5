import visualAssets from '../config/visual-assets.json'

export default defineAppConfig({
  pages: [
    'pages/index/index'
  ],
  preloadDataList: [visualAssets.horizon],
  window: {
    backgroundTextStyle: 'light',
    navigationStyle: 'custom',
    navigationBarBackgroundColor: '#05090F',
    navigationBarTitleText: '数理炼气篇',
    navigationBarTextStyle: 'white',
  },
})
