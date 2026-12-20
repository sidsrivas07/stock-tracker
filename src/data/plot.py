"""Save a chart without opening an interactive window."""
import os
from pathlib import Path


def plot_prices(frame, symbol, output):
    if frame.empty:
        raise ValueError('No prices to plot')
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault('MPLCONFIGDIR', str(output.parent / '.matplotlib'))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(frame.index, frame['close'], label='Provider close')
    ax.plot(frame.index, frame['adj_close'], label='Adjusted close', alpha=.75)
    ax.set(title=f'{symbol}: daily prices', xlabel='Date', ylabel='INR')
    ax.legend(); ax.grid(alpha=.2); fig.tight_layout()
    fig.savefig(output, dpi=140)
    plt.close(fig)
