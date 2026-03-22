export default defineAppConfig({
  pages: [
    'pages/login/index',
    'pages/history/index',
    'pages/new-campaign/index',
    'pages/progress/index',
    'pages/report-detail/index',
  ],
  window: {
    navigationBarTitleText: '\u65b0\u54c1\u79cd\u8349\u7b56\u5212',
    navigationBarBackgroundColor: '#FFF7EE',
    navigationBarTextStyle: 'black',
    backgroundColor: '#F6E8D8',
    backgroundTextStyle: 'light',
  },
  tabBar: {
    color: '#9C6B42',
    selectedColor: '#D5562A',
    backgroundColor: '#FFF7EE',
    borderStyle: 'black',
    list: [
      {
        pagePath: 'pages/history/index',
        text: '\u65b9\u6848\u5e93',
      },
      {
        pagePath: 'pages/new-campaign/index',
        text: '\u65b0\u5efa\u4efb\u52a1',
      },
    ],
  },
})