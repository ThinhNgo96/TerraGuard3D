"""Hình dùng trong báo cáo và tab Người 3."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap, LightSource
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from .doi_chieu import LEVELS

INK = '#193248'
BLUE = '#126B83'
ORANGE = '#C74E2E'
COLORS = ['#dbeadf', '#efdfb8', '#e59754', '#b84932']
plt.rcParams.update({'font.family': 'DejaVu Sans', 'text.color': INK,
                     'axes.labelcolor': INK, 'xtick.color': INK, 'ytick.color': INK,
                     'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.spines.left': False, 'axes.edgecolor': '#a9b7c1'})


def finish(fig, file):
    fig.savefig(file, dpi=180, facecolor='white', bbox_inches='tight', pad_inches=.19)
    plt.close(fig)


def chart(daily, out):
    fig, ax = plt.subplots(figsize=(11, 4.2))
    x = np.arange(1, 32)
    colors = ['#92b6c4']*31
    colors[21:24] = [BLUE]*3
    colors[25:28] = [ORANGE]*3
    ax.bar(x, daily.precip_mm, color=colors, width=.76)
    ax.plot(x, daily.mean_unique_mm, color=INK, lw=1.25, marker='o', ms=3)
    ax.set_xticks(x)
    ax.set_xlim(.3,31.7)
    mx = max(daily.precip_mm.max(), daily.mean_unique_mm.max())
    ax.set_ylim(0, mx*1.21)
    for day in (11,28):
        val = daily.precip_mm.iloc[day-1]
        ax.text(day, val+mx*.035, f'{val:.1f}', ha='center', weight='bold')
    ax.set_axisbelow(True)
    ax.grid(axis='y', color='#dfe7ed')
    ax.set_ylabel('mm/ngày')
    ax.set_xlabel('Ngày trong tháng 10/2020')
    ax.set_title('Mưa ngày trong khung Trà Leng', loc='left', weight='bold', fontsize=16, pad=37)
    ax.legend(handles=[Patch(color='#92b6c4',label='Open-Meteo tại điểm giữa'),
                       Patch(color=BLUE,label='22–24/10'),Patch(color=ORANGE,label='26–28/10'),
                       Line2D([],[],color=INK,marker='o',ms=3,label='Trung bình các ô nguồn khác nhau')],
              ncol=4, frameon=False, loc='lower left',bbox_to_anchor=(-.01,1),fontsize=9)
    finish(fig, out / 'bieu_do_mua_thang10_2020.png')


def maps(dem, grid, slides, surfaces, classes, out):
    x0,y0,x1,y1 = grid['bounds_utm']
    extent = [x0, x1, y0, y1]
    light = LightSource(azdeg=315, altdeg=43).hillshade(dem, dx=30, dy=30)
    for is_rain, data, filename in [(True, surfaces,'ban_do_mua.png'),(False,classes,'kiem_chung_molave_vs_it_mua.png')]:
        fig, axes = plt.subplots(1, 2, figsize=(11.3,6.4))
        fig.subplots_adjust(left=.02, right=.98, bottom=.20, top=.84,wspace=.045)
        title = 'Tổng mưa ba ngày tại Trà Leng' if is_rain else 'Đối chiếu hai bản đồ nguy cơ với cùng bộ vết Molave'
        fig.text(.063,.979,title,weight='bold',fontsize=15,va='top')
        for ax, key, name in zip(axes, ['dry','molave'], ['22–24/10/2020   Kỳ ít mưa','26–28/10/2020   Bão Molave']):
            ax.set_title(name,loc='left',fontsize=11,pad=9)
            ax.imshow(light, extent=extent,cmap='gray',vmin=0,vmax=1)
            opts = dict(cmap='YlGnBu',vmin=0,vmax=325) if is_rain else dict(cmap=ListedColormap(COLORS),vmin=0,vmax=3)
            image = ax.imshow(data[key],extent=extent,interpolation='nearest',alpha=.83,**opts)
            if not is_rain:
                slides.plot(ax=ax,facecolor='#112b40',edgecolor='#112b40',linewidth=.9)
            ax.set(xlim=(x0,x1),ylim=(y0,y1))
            ax.axis('off')
            ax.text(.94,.94,'N\n↑',ha='center',va='center',transform=ax.transAxes,fontsize=10,
                    bbox=dict(facecolor='white',edgecolor='none',alpha=.9))
            ax.plot([x0+400,x0+2400],[y0+450]*2,lw=4,color='white')
            ax.plot([x0+400,x0+2400],[y0+450]*2,lw=2,color=INK)
            ax.text(x0+1400,y0+610,'2 km',ha='center',fontsize=8,backgroundcolor='white')
        if is_rain:
            bar = fig.colorbar(image,cax=fig.add_axes([.17,.125,.66,.022]),orientation='horizontal')
            bar.set_label('mm/3 ngày   (Open-Meteo, nội suy theo quy trình của nhóm)')
        else:
            handles = [Patch(color=c,label=v) for c,v in zip(COLORS,LEVELS)]
            handles.append(Patch(color='#112b40',label='Vết Molave (S1)'))
            fig.legend(handles=handles,ncol=5,frameon=False,loc='lower center',bbox_to_anchor=(.5,.074))
        fig.text(.5,-.018,'Khung DEM Trà Leng, Nam Trà My     /     WGS 84 UTM 48N     /     Ô lưới 30 m',ha='center',fontsize=8)
        finish(fig, out / filename)
    # Vết lớn nhất giúp nhìn rõ biên đa giác so với các ô 30 m.
    feature = slides.loc[slides.area.idxmax()]
    point = feature.geometry.representative_point()
    fig, axes = plt.subplots(1, 2, figsize=(10.8, 5.8))
    fig.subplots_adjust(left=.02, right=.98, top=.83, bottom=.15, wspace=.05)
    fig.text(.065,.963,f"Vết #{feature.source_fid} trong khung 600 × 600 m",fontsize=15,weight='bold')
    for ax, key, label in zip(axes, ['dry','molave'], ['22–24/10/2020','26–28/10/2020']):
        ax.imshow(classes[key], extent=extent, cmap=ListedColormap(COLORS), vmin=0, vmax=3, interpolation='nearest')
        slides.boundary.plot(ax=ax, color=INK, linewidth=1.5)
        ax.scatter(point.x,point.y,s=46,facecolor='white',edgecolor=INK,zorder=5)
        ax.set_xlim(point.x-300, point.x+300)
        ax.set_ylim(point.y-300, point.y+300)
        ax.plot([point.x-265,point.x-165],[point.y-260]*2, color=INK,lw=2.5)
        ax.text(point.x-215,point.y-246,'100 m',ha='center',fontsize=8,backgroundcolor='white')
        ax.text(.93,.92,'N ↑',transform=ax.transAxes,ha='center',backgroundcolor='white')
        ax.set_title(label,loc='left',fontsize=11)
        ax.axis('off')
    fig.legend(handles=handles[:4]+[Line2D([],[],color=INK,label='Biên vết'),
               Line2D([],[],color=INK,lw=0,marker='o',mfc='white',label='Điểm đại diện')],
               ncol=6,frameon=False,loc='lower center',bbox_to_anchor=(.5,.029),fontsize=9)
    finish(fig, out / 'chi_tiet_vet.png')
