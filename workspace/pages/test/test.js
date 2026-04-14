Page({
  data: {
    userName: '方杭川',
    count: 0,
    arr: [ '重庆', '四川', '北京']
  },
  changeName: function() {
    console.log("当前名字是: " + this.data.userName);
    this.setData({
      userName: '张三',
      count: this.data.count + 1
    })
  },
  sayHello: function() {
    console.log("你好," + this.data.userName)
  },
  bindTest() {
    console.log("你点击了姓名")
  }
})
