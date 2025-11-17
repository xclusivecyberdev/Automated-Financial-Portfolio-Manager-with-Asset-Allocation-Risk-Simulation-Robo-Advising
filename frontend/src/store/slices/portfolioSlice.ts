import { createSlice, PayloadAction } from '@reduxjs/toolkit';

interface Portfolio {
  id: number;
  name: string;
  value: number;
  holdings: Record<string, number>;
}

interface PortfolioState {
  portfolios: Portfolio[];
  currentPortfolio: Portfolio | null;
  loading: boolean;
  error: string | null;
}

const initialState: PortfolioState = {
  portfolios: [],
  currentPortfolio: null,
  loading: false,
  error: null,
};

const portfolioSlice = createSlice({
  name: 'portfolio',
  initialState,
  reducers: {
    setPortfolios: (state, action: PayloadAction<Portfolio[]>) => {
      state.portfolios = action.payload;
    },
    setCurrentPortfolio: (state, action: PayloadAction<Portfolio>) => {
      state.currentPortfolio = action.payload;
    },
    setLoading: (state, action: PayloadAction<boolean>) => {
      state.loading = action.payload;
    },
    setError: (state, action: PayloadAction<string | null>) => {
      state.error = action.payload;
    },
  },
});

export const { setPortfolios, setCurrentPortfolio, setLoading, setError } = portfolioSlice.actions;
export default portfolioSlice.reducer;
