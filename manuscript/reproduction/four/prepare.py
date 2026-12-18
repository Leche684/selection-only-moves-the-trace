"""Keep the distributed baseline source unchanged. Export its definitions up to main()."""
from pathlib import Path
build=Path('build')
build.mkdir(exist_ok=True)
for name in ['lower','upper']:
    s=Path('base',name+'.cpp').read_text()
    assert s.count('int main(')==1
    build.joinpath(name+'.h').write_text(s.split('int main(')[0])
