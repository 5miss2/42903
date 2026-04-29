from app import create_app

app = create_app('development')

if __name__ == '__main__':
    print('=' * 50)
    print('共享储物柜系统 - 启动中...')
    print('=' * 50)
    print()
    print('系统功能:')
    print('  - 柜子管理: 创建、编辑、删除柜子')
    print('  - 时段租用: 按小时/按天灵活租用')
    print('  - 扫码开柜: 生成临时二维码开门')
    print('  - 远程释放: 管理员远程控制')
    print('  - 押金收取: 在线缴纳/退还押金')
    print('  - 使用记录: 完整记录查询')
    print('  - 故障报修: 一键报修和处理')
    print()
    print('测试账户:')
    print('  管理员: admin / admin123')
    print()
    print('访问地址: http://localhost:5000')
    print('=' * 50)
    
    app.run(debug=True, host='0.0.0.0', port=5000)
